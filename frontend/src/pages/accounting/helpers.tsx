/** Non-component helpers shared by the Accounting tools. */

const moneyFmt = new Intl.NumberFormat('en-US', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

/** 1,234.56 — negatives in parentheses, null as an em dash. */
export function money(n: number | null | undefined): string {
  if (n === null || n === undefined) return '—'
  return n < 0 ? `(${moneyFmt.format(-n)})` : moneyFmt.format(n)
}

/** Download rows as a CSV file (opens in Excel). */
export function downloadCsv(rows: (string | number | null | undefined)[][], filename: string) {
  const cell = (v: string | number | null | undefined) => {
    const s = v === null || v === undefined ? '' : String(v)
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
  }
  const blob = new Blob([rows.map((r) => r.map(cell).join(',')).join('\r\n')], {
    type: 'text/csv;charset=utf-8',
  })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

const UNASSIGNED = 'No manager assigned'

/** Results grouped by the association's manager (A–Z, unassigned last),
 * each group sorted by association name. */
export function groupByManager<T extends { association: string; manager?: string | null }>(
  results: T[],
): { manager: string; results: T[] }[] {
  const groups = new Map<string, T[]>()
  for (const r of results) {
    const key = r.manager || UNASSIGNED
    groups.set(key, [...(groups.get(key) ?? []), r])
  }
  return [...groups.entries()]
    .sort(([a], [b]) => (a === UNASSIGNED ? 1 : b === UNASSIGNED ? -1 : a.localeCompare(b)))
    .map(([manager, rs]) => ({
      manager,
      results: [...rs].sort((x, y) => x.association.localeCompare(y.association)),
    }))
}
