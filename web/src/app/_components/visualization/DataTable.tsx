import React from "react";

interface DataTableProps {
  data: Record<string, any>[];
  columns: string[];
}

export function DataTable({ data, columns }: DataTableProps) {
  if (!data || data.length === 0) {
    return <div className="text-gray-500 italic">No data available</div>;
  }

  return (
    <div className="overflow-x-auto rounded-md border border-gray-200">
      <table className="min-w-full divide-y divide-gray-200 text-sm">
        <thead className="bg-gray-50">
          <tr>
            {columns.map((col) => (
              <th
                key={col}
                scope="col"
                className="px-4 py-2 text-left font-medium text-gray-500 uppercase tracking-wider"
              >
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-200">
          {data.map((row, idx) => (
            <tr key={idx} className={idx % 2 === 0 ? "bg-white" : "bg-gray-50"}>
              {columns.map((col) => (
                <td key={`${idx}-${col}`} className="px-4 py-2 whitespace-nowrap text-gray-700">
                  {row[col]?.toString() ?? "-"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
