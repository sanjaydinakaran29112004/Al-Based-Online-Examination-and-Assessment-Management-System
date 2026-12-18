import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Clock } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import { AlertBanner } from "../../components/ui";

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

      <div className="ui-card p-6 sm:p-8 space-y-6">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 bg-[#F4F7F9] rounded-xl border border-[#DCE4E8] text-sm">
          <div><p className="text-xs text-[#64748B]">Duration</p><p className="font-bold text-[#172B36] mt-0.5">{info.duration + (info.extraTimeMinutes || 0)} mins</p></div>
          <div><p className="text-xs text-[#64748B]">Total Questions</p><p className="font-bold text-[#172B36] mt-0.5">{info.totalQuestions}</p></div>
          <div><p className="text-xs text-[#64748B]">Total Marks</p><p className="font-bold text-[#172B36] mt-0.5">{info.totalMarks}</p></div>
          <div><p className="text-xs text-[#64748B]">Passing Marks</p><p className="font-bold text-[#172B36] mt-0.5">{info.passingMarks}</p></div>
          {(info.startTime || info.endTime) && (
            <div className="col-span-2 sm:col-span-4 pt-3 mt-1 border-t border-[#DCE4E8] flex flex-wrap items-center gap-2 text-xs">
              <Clock className="w-4 h-4 text-[#0F766E] shrink-0" />
              <span className="font-semibold text-[#64748B]">Timing Period:</span>
              <span className="font-bold text-[#172B36]">
                {info.startTime ? new Date(info.startTime).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "Open"}
                {" — "}
                {info.endTime ? new Date(info.endTime).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "No deadline"}
              </span>
            </div>
          )}
        </div>

        <div>
          <h2 className="text-sm font-bold text-[#172B36] mb-2">Examination Instructions</h2>
          <p className="text-sm text-[#64748B] whitespace-pre-line leading-relaxed">{info.instructions}</p>
        </div>

        <AlertBanner
          type="info"
          title="Examination Activity & Server Timer Notice"
          message="The examination timer is server-authoritative and automatically submits your saved answers at 00:00. Page visibility and network status events are recorded as review indicators only."
        />

        <label className="flex items-center gap-2.5 text-sm text-[#172B36] cursor-pointer">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(e) => setConfirmed(e.target.checked)}
            className="w-4 h-4 rounded border-slate-300 text-[#0F766E] focus:ring-[#0F766E]"
          />
          <span>I have read and understood the examination rules and instructions.</span>
        </label>

        <div className="flex justify-end gap-3 pt-2 border-t border-[#DCE4E8]">
          <button
            onClick={() => navigate("/student/examinations")}
            className="px-4 py-2 rounded-lg border border-[#DCE4E8] text-sm font-semibold text-[#172B36] hover:bg-[#F4F7F9]"
          >
            Back
          </button>
          <button
            disabled={!confirmed || starting}
            onClick={handleStart}
            className="px-6 py-2.5 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] disabled:opacity-50 shadow-sm"
          >
            {starting ? "Starting..." : "Start Examination"}
          </button>
        </div>
      </div>
    </div>
  );
}
