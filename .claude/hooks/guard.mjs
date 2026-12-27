// Hook PreToolUse dla Bash: zatrzymuje polecenia, których w tym projekcie nie wykonujemy nigdy.
// Wejście: JSON na stdin (tool_input.command). Wyjście z kodem 2 blokuje polecenie, a stderr trafia do Claude.
// why: reguły `permissions.deny` dopasowują początek polecenia; ten hook patrzy na całą treść
// (np. `git -C x push --force`, `cd backend && cat .env`).

let raw = "";
process.stdin.on("data", (d) => (raw += d));
process.stdin.on("end", () => {
  let cmd = "";
  try {
    cmd = JSON.parse(raw).tool_input?.command ?? "";
  } catch {
    process.exit(0);
  }
  const rules = [
    [/\bgit\b[^|;&]*\bpush\b[^|;&]*(--force(?!-with-lease)|\s-f\b|--force-with-lease)/, "Bez force-push. Zrób nowy commit albo scal main do gałęzi."],
    // why: `main` tylko jako cały cel wypchnięcia; gałąź `krok-2-main-menu` jest w porządku.
    [/\bgit\b[^|;&]*\bpush\b[^|;&]*[\s:]main(?=\s|$)/, "Do main wchodzimy tylko przez PR (/pr)."],
    [/\bgit\b[^|;&]*\badd\b[^|;&]*\s(-f|--force)\b/, "Bez git add -f: pliki pominięte przez Gita (katalog prywatne/) nie mogą trafić do publicznego repozytorium."],
    [/\b(curl|wget)\b[^;&]*\|\s*(sudo\s+)?(ba|z)?sh\b/, "Bez uruchamiania skryptów prosto z internetu. Użyj menedżera pakietów z plikiem blokady."],
    [/--no-verify\b/, "Bez --no-verify. Napraw przyczynę, którą zgłasza hook."],
    [/(^|[\s;&|(])(cat|less|more|head|tail|type|bat|grep|rg|sed|awk)\b[^|;&]*(^|[\s/"'])\.env(\.[\w.-]+)?(?<!\.example)([\s"']|$)/, "Nie czytamy plików .env. Zmienne opisuje .env.example."],
    [/\bgh\s+pr\s+merge\b[^|;&]*--admin\b/, "Bez --admin: scalenie musi przejść wymagane sprawdzenia."],
    [/\bgh\s+pr\s+merge\b/, "PR scala tylko skrypt: node scripts/pr-merge.mjs <numer> (skill /pr). Skrypt sprawdza listę „stop” i czeka na zielone sprawdzenia."],
    [/\bgh\s+pr\s+edit\b[^|;&]*(--add-label[=\s]+["']?[^|;&]*zgoda-krystiana|--remove-label[=\s]+["']?[^|;&]*czeka-na-krystiana)/, "Etykietę zgoda-krystiana nadaje, a czeka-na-krystiana zdejmuje tylko Krystian."],
    [/\bgh\s+pr\s+review\b[^|;&]*--approve\b/, "Własnych PR nie zatwierdzamy. O scaleniu decydują sprawdzenia i lista „stop”."],
    [/\bgh\s+(secret|variable)\b/, "Sekrety i zmienne repozytorium ustawia Krystian."],
    [/\b(ssh|scp|rsync)\s/, "Ten projekt nie łączy się z serwerami z sesji Claude Code. Wdrożenie uruchamia Krystian (docs/20-wdrozenie-vps.md)."],
    [/\bDROP\s+(TABLE|DATABASE)\b/i, "Usuwanie tabel i baz: lista „stop” (docs/15-praca-autonomiczna.md)."],
  ];
  for (const [re, why] of rules) {
    if (re.test(cmd)) {
      process.stderr.write(`guard.mjs: zatrzymane. ${why}\n`);
      process.exit(2);
    }
  }
  process.exit(0);
});
