import React, { useEffect, useState } from "react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar } from "recharts";
import api from "../../services/api";
import PageHeader from "../../components/common/PageHeader";
import StatCard from "../../components/common/StatCard";

export default function StudentPerformance() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/analytics/student")
      .then((res) => setData(res.data.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8 text-sm text-[#64748B]">Loading performance analytics...</div>;
  const summary = data?.summary || {};

  return (
    <div className="space-y-6">
      <PageHeader title="Performance Analytics" subtitle="Analyze your examination progress, subject averages, and topic-wise accuracy." />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Examinations Attended" value={summary.totalAttended} color="forest" />
        <StatCard title="Average Percentage" value={`${summary.averagePercentage || 0}%`} color="sage" />
        <StatCard title="Highest Score" value={`${summary.highestScore || 0}%`} color="terracotta" />
        <StatCard title="Pass Rate" value={`${summary.passRate || 0}%`} color="amber" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="ui-card p-6">
          <h2 className="text-base font-bold text-[#172B36] mb-4">Progress Over Time</h2>
          {data?.progressOverTime?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.progressOverTime}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" />
                  <XAxis dataKey="examinationTitle" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="percentage" stroke="#0F766E" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-[#64748B] py-12 text-center">No published results yet to plot progress.</p>
          )}
        </div>

        <div className="ui-card p-6">
          <h2 className="text-base font-bold text-[#172B36] mb-4">Topic-wise Accuracy (%)</h2>
          {data?.topicPerformance?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.topicPerformance}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" />
                  <XAxis dataKey="topic" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="accuracy" fill="#0891B2" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-[#64748B] py-12 text-center">No topic breakdown available yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
