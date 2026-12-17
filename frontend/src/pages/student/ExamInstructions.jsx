import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";

export default function ExamInstructions() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [info, setInfo] = useState(null);
  const [confirmed, setConfirmed] = useState(false);
  const [starting, setStarting] = useState(false);

  useEffect(() => {
    api.get(`/student/examinations/${id}/instructions`)
      .then((res) => setInfo(res.data.data))
      .catch((err) => showToast(err.response?.data?.message || "Failed to load instructions", "error"));
  }, [id, showToast]);

  const handleStart = async () => {
    setStarting(true);
    try {
      const res = await api.post(`/examinations/${id}/start`);
      const attemptId = res.data.data?.attempt?.id;
      navigate(`/student/attempts/${attemptId}`);
    } catch (err) {
      showToast(err.response?.data?.message || "Unable to start examination", "error");
      setStarting(false);
    }
  };

  if (!info) {
    return <div className="p-8 text-center text-sm text-[#64748B]">Loading examination instructions...</div>;
  }

  return (
    <div className="max-w-3xl mx-auto">
      <PageHeader title={info.title} subtitle={`Examination Code: ${info.code}`} />

      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-6">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 bg-[#F8FAFC] rounded-lg border border-[#E2E8F0] text-sm">
          <div><p className="text-xs text-[#64748B]">Duration</p><p className="font-bold">{info.duration + (info.extraTimeMinutes || 0)} mins</p></div>
          <div><p className="text-xs text-[#64748B]">Total Questions</p><p className="font-bold">{info.totalQuestions}</p></div>
          <div><p className="text-xs text-[#64748B]">Total Marks</p><p className="font-bold">{info.totalMarks}</p></div>
          <div><p className="text-xs text-[#64748B]">Passing Marks</p><p className="font-bold">{info.passingMarks}</p></div>
        </div>

        <div>
          <h2 className="text-sm font-bold text-[#0F172A] mb-2">Examination Instructions</h2>
          <p className="text-sm text-[#64748B] whitespace-pre-line leading-relaxed">{info.instructions}</p>
        </div>

        <div className="p-4 rounded-lg bg-blue-50 border border-blue-100 text-xs text-blue-900 space-y-1">
          <p className="font-semibold">Examination Activity & Timer Notice</p>
          <p>• The examination timer is controlled by the server and will automatically submit your saved answers when the deadline expires.</p>
          <p>• Page visibility changes and network disconnection/reconnection events are recorded as review indicators only.</p>
        </div>

        <label className="flex items-center gap-2.5 text-sm text-[#0F172A] cursor-pointer">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(e) => setConfirmed(e.target.checked)}
            className="w-4 h-4 rounded border-slate-300 text-[#2563EB]"
          />
          <span>I have read and understood the examination rules and instructions.</span>
        </label>

        <div className="flex justify-end gap-3">
          <button
            onClick={() => navigate("/student/examinations")}
            className="px-4 py-2 rounded-lg border border-[#E2E8F0] text-sm font-medium text-[#0F172A]"
          >
            Back
          </button>
          <button
            disabled={!confirmed || starting}
            onClick={handleStart}
            className="px-6 py-2.5 rounded-lg bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700 disabled:opacity-50"
          >
            {starting ? "Starting..." : "Start Examination"}
          </button>
        </div>
      </div>
    </div>
  );
}
