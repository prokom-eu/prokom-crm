import { SystemStatus } from "@/features/system-status/components/SystemStatus";

export default function PanelHomePage() {
  return (
    <main className="flex flex-col gap-4 p-6">
      <h1 className="text-2xl font-semibold">PRO-KOM System</h1>
      <SystemStatus />
    </main>
  );
}
