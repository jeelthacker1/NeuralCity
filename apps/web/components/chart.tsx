"use client";
import { useEffect, useRef } from "react";
import * as echarts from "echarts";
export default function Chart({
  labels,
  series,
  height = 240,
}: {
  labels: string[];
  series: { name: string; data: number[]; color: string }[];
  height?: number;
}) {
  const el = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!el.current) return;
    const chart = echarts.init(el.current);
    chart.setOption({
      animationDuration: 350,
      aria: { enabled: true, decal: { show: true } },
      tooltip: { trigger: "axis" },
      legend: { bottom: 0, textStyle: { color: "#8999ae" } },
      grid: { left: 48, right: 20, top: 20, bottom: 48 },
      xAxis: {
        type: "category",
        data: labels,
        axisLabel: { color: "#8999ae" },
        axisLine: { lineStyle: { color: "#29384b" } },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#8999ae" },
        splitLine: { lineStyle: { color: "#273247", type: "dashed" } },
      },
      series: series.map((s) => ({
        name: s.name,
        data: s.data,
        type: "line",
        smooth: true,
        symbol: "none",
        lineStyle: { width: 2.5, color: s.color },
        itemStyle: { color: s.color },
        areaStyle: { color: s.color, opacity: 0.06 },
      })),
    });
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(el.current);
    return () => {
      observer.disconnect();
      chart.dispose();
    };
  }, [labels, series]);
  return (
    <div
      ref={el}
      style={{ height, width: "100%" }}
      role="img"
      aria-label={series
        .map((s) => `${s.name}: ${s.data.length} observations`)
        .join("; ")}
    />
  );
}
