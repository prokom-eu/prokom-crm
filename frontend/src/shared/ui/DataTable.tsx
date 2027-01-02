/* eslint-disable jsx-a11y/no-redundant-roles, jsx-a11y/no-interactive-element-to-noninteractive-role --
   why: w wąskiej karcie tabela ma `display: block`, a wtedy część przeglądarek przestaje podawać
   czytnikom ekranu role wiersza i komórki. Wpisane wprost zostają. */
import { clsx } from "clsx";
import type { ReactNode } from "react";

export interface Column<Row> {
  key: string;
  header: string;
  /** `null`: nie dotyczy tego wiersza, więc lista pomija też nazwę kolumny. */
  cell: (row: Row) => ReactNode;
  /** Numer, data, kwota, jednostka: zostaje w jednym wierszu, a miejsce oddaje nazwa. */
  isShort?: boolean;
}

interface Props<Row> {
  caption: string;
  columns: readonly Column<Row>[];
  rows: readonly Row[];
  rowKey: (row: Row) => string;
  /** Dużo kolumn albo przyciski w wierszu: listą zostaje dłużej, zanim wszystko się zmieści. */
  isWide?: boolean;
}

/**
 * Tabela, a w wąskiej karcie lista wierszy z nazwami kolumn przy wartościach. Decyduje szerokość
 * karty, a nie okna, bo menu ma zmienną szerokość.
 */
export function DataTable<Row>({ caption, columns, rows, rowKey, isWide }: Props<Row>) {
  return (
    <div className={isWide ? "@container/wide-table" : "@container/table"}>
      <table role="table" aria-label={caption} className="block w-full text-left as-table:table">
        <thead role="rowgroup" className="sr-only as-table:not-sr-only as-table:table-header-group">
          <tr role="row">
            {columns.map((column, at) => (
              <th
                key={column.key}
                role="columnheader"
                aria-colindex={at + 1}
                scope="col"
                className="border-b border-hairline pr-4 pb-3 text-small wrap-normal font-name text-ink-muted"
              >
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody role="rowgroup" className="block as-table:table-row-group">
          {rows.map((row) => (
            <tr
              key={rowKey(row)}
              role="row"
              className="group block border-b border-hairline py-3 last:border-0 as-table:table-row"
            >
              {columns.map((column, at) => {
                const cell = column.cell(row);
                return (
                  <td
                    key={column.key}
                    role="cell"
                    // why: ukryta komórka znika czytnikowi, a następne mają zostać w swoich kolumnach.
                    aria-colindex={at + 1}
                    className={clsx(
                      "items-baseline gap-3 py-1 align-middle wrap-anywhere tabular-nums as-table:table-cell as-table:border-b as-table:border-hairline as-table:py-3.5 as-table:group-last:border-0 as-table:pr-4",
                      cell === null ? "hidden" : "flex",
                      !column.isShort && "as-table:min-w-28",
                    )}
                  >
                    <span
                      // why: czytnik ekranu bierze nazwę kolumny z nagłówka, więc tu byłaby drugi raz.
                      aria-hidden
                      className="w-28 shrink-0 text-small text-ink-muted as-table:hidden"
                    >
                      {column.header}
                    </span>
                    <span className={clsx("min-w-0 flex-1", column.isShort && "whitespace-nowrap")}>
                      {cell}
                    </span>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
