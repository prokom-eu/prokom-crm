/* eslint-disable jsx-a11y/no-redundant-roles, jsx-a11y/no-interactive-element-to-noninteractive-role --
   why: w wąskiej karcie tabela ma `display: block`, a wtedy część przeglądarek przestaje podawać
   czytnikom ekranu role wiersza i komórki. Wpisane wprost zostają. */
import { clsx } from "clsx";
import type { ReactNode } from "react";

export interface Column<Row> {
  key: string;
  header: string;
  cell: (row: Row) => ReactNode;
  /** Numer, data, kwota: zostaje w jednym wierszu, a miejsce oddaje nazwa. */
  isNumber?: boolean;
}

interface Props<Row> {
  caption: string;
  columns: readonly Column<Row>[];
  rows: readonly Row[];
  rowKey: (row: Row) => string;
}

/**
 * Tabela, a w wąskiej karcie lista wierszy z nazwami kolumn przy wartościach. Decyduje szerokość
 * karty, a nie okna, bo menu ma zmienną szerokość.
 */
export function DataTable<Row>({ caption, columns, rows, rowKey }: Props<Row>) {
  return (
    <div className="@container">
      <table role="table" aria-label={caption} className="block w-full text-left @2xl:table">
        <thead role="rowgroup" className="sr-only @2xl:not-sr-only @2xl:table-header-group">
          <tr role="row">
            {columns.map((column) => (
              <th
                key={column.key}
                role="columnheader"
                scope="col"
                className="border-b border-hairline pr-4 pb-3 text-small wrap-normal font-name text-ink-muted"
              >
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody role="rowgroup" className="block @2xl:table-row-group">
          {rows.map((row) => (
            <tr
              key={rowKey(row)}
              role="row"
              className="group block border-b border-hairline py-3 last:border-0 @2xl:table-row"
            >
              {columns.map((column) => (
                <td
                  key={column.key}
                  role="cell"
                  // why: w środku słowa łamie się tylko pierwsza kolumna, bo inaczej tabela ściska krótkie.
                  className="flex items-baseline gap-3 py-1 align-middle wrap-anywhere tabular-nums @2xl:table-cell @2xl:border-b @2xl:border-hairline @2xl:py-3.5 @2xl:group-last:border-0 @2xl:pr-4 @2xl:not-first:wrap-break-word"
                >
                  <span
                    // why: czytnik ekranu bierze nazwę kolumny z nagłówka, więc tu byłaby drugi raz.
                    aria-hidden
                    className="w-28 shrink-0 text-small text-ink-muted @2xl:hidden"
                  >
                    {column.header}
                  </span>
                  <span className={clsx("min-w-0 flex-1", column.isNumber && "whitespace-nowrap")}>
                    {column.cell(row)}
                  </span>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
