"use client";

import {
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
} from "recharts";

interface Props {
  technical: number | null;
  communication: number | null;
  confidence: number | null;
  behaviour: number | null;
  coding: number | null;
}

export default function ScoreRadarChart({ technical, communication, confidence, behaviour, coding }: Props) {
  const data = [
    { category: "Technical", score: technical ?? 0 },
    { category: "Communication", score: communication ?? 0 },
    { category: "Confidence", score: confidence ?? 0 },
    { category: "Behaviour", score: behaviour ?? 0 },
    { category: "Coding", score: coding ?? 0 },
  ];

  return (
    <div className="card h-80">
      <h3 className="text-sm text-muted uppercase tracking-wide mb-2">Performance Breakdown</h3>
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data} outerRadius="70%">
          <PolarGrid stroke="#2E323F" />
          <PolarAngleAxis dataKey="category" tick={{ fill: "#9AA0AE", fontSize: 12 }} />
          <Radar dataKey="score" stroke="#5B6EF5" fill="#5B6EF5" fillOpacity={0.35} />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
