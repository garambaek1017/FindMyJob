"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import JobCard from "../components/JobCard";

const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

function isActiveJob(job) {
  if (!job.deadline_sort) return true;
  const today = new Date();
  const localToday = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
  return job.deadline_sort >= localToday;
}

export default function FavoritesPage() {
  const [jobs, setJobs] = useState([]);
  const [sort, setSort] = useState("deadline");
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ favorites_only: "true", sort, limit: "500" });
      const response = await fetch(`${API}/api/jobs?${params}`);
      if (!response.ok) throw new Error("관심 공고를 불러오지 못했습니다.");
      const data = await response.json();
      setJobs(data.items.filter(isActiveJob));
      setMessage("");
    } catch (error) { setMessage(error.message); }
    finally { setLoading(false); }
  }, [sort]);

  useEffect(() => { load(); }, [load]);

  async function patchJob(job, path, body) {
    const response = await fetch(`${API}/api/jobs/${job.id}/${path}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!response.ok) throw new Error("상태 저장에 실패했습니다.");
    return response.json();
  }

  async function toggleFavorite(job) {
    try {
      await patchJob(job, "favorite", { favorite: !job.is_favorite });
      setJobs(current => current.filter(item => item.id !== job.id));
    } catch (error) { setMessage(error.message); }
  }

  async function toggleApplied(job) {
    const status = job.application_status === "applied" ? "not_applied" : "applied";
    try {
      const updated = await patchJob(job, "application", { status });
      setJobs(current => current.map(item => item.id === job.id ? { ...item, application_status: updated.application_status } : item));
    } catch (error) { setMessage(error.message); }
  }

  return <main>
    <header className="subpage-header">
      <div><p className="eyebrow">SAVED JOBS</p><h1>관심 공고</h1><p className="subtitle">지원 여부까지 내 컴퓨터에 안전하게 기록됩니다.</p></div>
      <Link className="nav-link" href="/">← 전체 공고</Link>
    </header>
    <section className="favorites-toolbar">
      <strong>{jobs.length}개 저장됨</strong>
      <div className="sort-buttons" aria-label="관심 공고 정렬">
        <button className={sort === "deadline" ? "active" : ""} onClick={() => setSort("deadline")}>마감 임박순</button>
        <button className={sort === "recent" ? "active" : ""} onClick={() => setSort("recent")}>최근 저장순</button>
      </div>
    </section>
    {message && <p className="message">{message}</p>}
    <section className="jobs">
      {loading ? <p className="empty">불러오는 중…</p> : jobs.length === 0 ? <div className="empty-state"><span>♡</span><h2>아직 저장한 공고가 없어요.</h2><p>전체 공고에서 하트를 눌러 모아보세요.</p><Link className="nav-link" href="/">공고 둘러보기 →</Link></div> : jobs.map(job => <JobCard key={job.id} job={job} onToggleFavorite={toggleFavorite} onToggleApplied={toggleApplied} showApplication />)}
    </section>
  </main>;
}
