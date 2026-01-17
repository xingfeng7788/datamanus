"use client";

import React from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  AreaChart,
  Area,
} from "recharts";

interface DataChartProps {
  type: "bar" | "line" | "area";
  data: Record<string, any>[];
  xAxisKey?: string;
  seriesKeys?: string[];
  colors?: string[];
}

const DEFAULT_COLORS = [
  "#2563eb", // blue-600
  "#dc2626", // red-600
  "#16a34a", // green-600
  "#d97706", // amber-600
  "#9333ea", // purple-600
];

export function DataChart({
  type,
  data,
  xAxisKey,
  seriesKeys,
  colors = DEFAULT_COLORS,
}: DataChartProps) {
  if (!data || data.length === 0) return null;

  // Inference defaults if keys not provided
  const keys = Object.keys(data[0] ?? {});
  const actualXKey = xAxisKey ?? keys[0];
  const actualSeriesKeys = seriesKeys ?? keys.filter((k) => k !== actualXKey);

  const renderChart = () => {
    switch (type) {
      case "bar":
        return (
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey={actualXKey} />
            <YAxis />
            <Tooltip />
            <Legend />
            {actualSeriesKeys.map((key, index) => (
              <Bar
                key={key}
                dataKey={key}
                fill={colors[index % colors.length]}
                radius={[4, 4, 0, 0]}
              />
            ))}
          </BarChart>
        );
      case "line":
        return (
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey={actualXKey} />
            <YAxis />
            <Tooltip />
            <Legend />
            {actualSeriesKeys.map((key, index) => (
              <Line
                key={key}
                type="monotone"
                dataKey={key}
                stroke={colors[index % colors.length]}
                strokeWidth={2}
                dot={{ r: 4 }}
              />
            ))}
          </LineChart>
        );
      case "area":
        return (
          <AreaChart data={data}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey={actualXKey} />
            <YAxis />
            <Tooltip />
            <Legend />
            {actualSeriesKeys.map((key, index) => (
              <Area
                key={key}
                type="monotone"
                dataKey={key}
                stackId="1"
                stroke={colors[index % colors.length]}
                fill={colors[index % colors.length]}
              />
            ))}
          </AreaChart>
        );
      default:
        return <div>Unsupported chart type</div>;
    }
  };

  return (
    <div className="h-[300px] w-full mt-4">
      <ResponsiveContainer width="100%" height="100%">
        {renderChart()}
      </ResponsiveContainer>
    </div>
  );
}
