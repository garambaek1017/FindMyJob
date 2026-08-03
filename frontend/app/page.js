"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import JobCard from "./components/JobCard";

const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
const SOURCES = ["", "게임잡", "잡코리아", "사람인", "리멤버"];
const LOCATION_OPTIONS = ["서울", "경기"];
const DEFAULT_KEYWORDS = "게임 서버 프로그래머, 백엔드 개발자, AI 개발자, 머신러닝, C#, Node.js";

function isActiveJob(job) {
  if (!job.deadline_sort) return true;
  const today = new Date();
  const localToday = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
  return job.deadline_sort >= localToday;
}

export default function Home() {
  const [jobs, setJobs] = useState([]);
  const [stats, setStats] = useState({ total: 0, sources: [] });
  const [query, setQuery] = useState("");
  const [source, setSource] = useState("");
  const [viewLocation, setViewLocation] = useState("");
  const [crawlKeywords, setCrawlKeywords] = useState(DEFAULT_KEYWORDS);
  const [locations, setLocations] = useState(["서울"]);
  const [aiBeginner, setAiBeginner] = useState(true);
  const [sort, setSort] = useState("recent");
  const [loading, setLoading] = useState(true);
  const [collecting, setCollecting] = useState(false);
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ q: query, source, location: viewLocation, ai_beginner: String(aiBeginner), sort });
      const res = await fetch(`${API}/api/jobs?${params}`);
      if (!res.ok) throw new Error("API 연결 실패");
      const data = await res.json();
      setJobs(data.items.filter(isActiveJob)); setStats(data.stats);
    } catch (error) { setMessage(`${error.message} — Python 서버가 실행 중인지 확인해 주세요.`); }
    finally { setLoading(false); }
  }, [query, source, viewLocation, aiBeginner, sort]);

  useEffect(() => { const timer = setTimeout(load, 250); return () => clearTimeout(timer); }, [load]);

  async function collect() {
    const keywords = [...new Set(crawlKeywords.split(/[,\n]/).map(item => item.trim()).filter(Boolean))];
    if (keywords.length === 0) { setMessage("크롤링 키워드를 하나 이상 입력해 주세요."); return; }
    if (keywords.length > 10) { setMessage("키워드는 최대 10개까지 입력할 수 있어요."); return; }
    if (locations.length === 0) { setMessage("수집할 지역을 하나 이상 선택해 주세요."); return; }
    setCollecting(true); setMessage(`${locations.join("·")} 지역의 관련 공고를 확인하고 있습니다. 몇 분 걸릴 수 있어요…`);
    try {
      const res = await fetch(`${API}/api/collect`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ keywords, locations }),
      });
      if (!res.ok) {
        const error = await res.json().catch(() => ({}));
        throw new Error(error.detail || "수집 API 오류");
      }
      const data = await res.json();
      const detail = data.report.map(item => `${item.source} ${item.found}건`).join(" · ");
      const errorCount = data.report.reduce((sum, item) => sum + item.errors.length, 0);
      setMessage(`${data.locations.join("·")} · “${data.keywords.join(", ")}” 결과 ${data.collected}건 · ${detail}${data.removed ? ` · 이전 결과 ${data.removed}건 정리` : ""}${errorCount ? ` · 일부 요청 오류 ${errorCount}건` : ""}`);
      await load();
    } catch (error) { setMessage(error.message || "수집에 실패했습니다."); }
    finally { setCollecting(false); }
  }

  async function toggleFavorite(job) {
    try {
      const response = await fetch(`${API}/api/jobs/${job.id}/favorite`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ favorite: !job.is_favorite }),
      });
      if (!response.ok) throw new Error("관심 공고 저장에 실패했습니다.");
      const updated = await response.json();
      setJobs(current => current.map(item => item.id === job.id ? { ...item, is_favorite: updated.is_favorite } : item));
      setStats(current => ({ ...current, favorite_count: Math.max(0, (current.favorite_count || 0) + (updated.is_favorite ? 1 : -1)) }));
    } catch (error) { setMessage(error.message); }
  }

  function toggleLocation(location) {
    setLocations(current => current.includes(location)
      ? current.filter(item => item !== location)
      : [...current, location]);
  }

  return <main>
    <header>
      <div><p className="eyebrow">PERSONAL JOB RADAR</p><h1>딱 맞는 개발 채용만,<br />한곳에서.</h1></div>
      <Link className="favorites-link" href="/favorites"><span>♥</span> 관심 공고 {stats.favorite_count || 0}</Link>
    </header>
    <section className="summary">
      <div><strong>{stats.total}</strong><span>저장된 공고</span></div>
      <div><strong>{locations.length ? locations.join("·") : "미선택"}</strong><span>수집 지역</span></div>
      <div><strong>경력 무관</strong><span>경력 조건</span></div>
    </section>
    <section className="collector">
      <div className="collector-copy">
        <p className="eyebrow">CRAWL KEYWORDS</p>
        <h2>어떤 공고를 찾을까요?</h2>
        <p>쉼표 또는 줄바꿈으로 최대 10개까지 입력하세요. 새 수집 결과가 기존 목록을 갱신합니다.</p>
      </div>
      <div className="collector-form">
        <fieldset className="location-options">
          <legend>수집 지역</legend>
          <div>
            {LOCATION_OPTIONS.map(location => <label key={location}>
              <input type="checkbox" checked={locations.includes(location)} onChange={() => toggleLocation(location)} />
              <span>{location}</span>
            </label>)}
          </div>
        </fieldset>
        <textarea aria-label="크롤링 키워드" value={crawlKeywords} onChange={event => setCrawlKeywords(event.target.value)} placeholder="예: Unity, 게임 서버, Python" rows="3" />
        <div className="collector-actions">
          <span>{[...new Set(crawlKeywords.split(/[,\n]/).map(item => item.trim()).filter(Boolean))].length}/10 keywords</span>
          <button className="collect-button" onClick={collect} disabled={collecting}>{collecting ? "전체 페이지 수집 중…" : "이 키워드로 수집"}</button>
        </div>
      </div>
    </section>
    <section className="toolbar">
      <input aria-label="공고 검색" value={query} onChange={e => setQuery(e.target.value)} placeholder="제목, 회사, 기술 키워드 검색" />
      <div className="filters">
        <label className="preference-toggle"><input type="checkbox" checked={aiBeginner} onChange={event => setAiBeginner(event.target.checked)} /><span>AI·머신러닝 신입 우선</span></label>
        <div className="sort-buttons" aria-label="공고 정렬">
          <button className={sort === "recent" ? "active" : ""} onClick={() => setSort("recent")}>추천·최신순</button>
          <button className={sort === "deadline" ? "active" : ""} onClick={() => setSort("deadline")}>마감 임박순</button>
        </div>
        <div className="regions" aria-label="저장된 공고 지역 필터">
          {["", ...LOCATION_OPTIONS].map(location => <button className={viewLocation === location ? "active" : ""} key={location || "all-regions"} onClick={() => setViewLocation(location)}>{location || "전 지역"}</button>)}
        </div>
        <div className="sources">{SOURCES.map(item => <button className={source === item ? "active" : ""} key={item || "all"} onClick={() => setSource(item)}>{item || "전체"}</button>)}</div>
      </div>
    </section>
    {message && <p className="message">{message}</p>}
    <section className="jobs">
      {loading ? <p className="empty">불러오는 중…</p> : jobs.length === 0 ? <p className="empty">아직 공고가 없습니다. 새 공고 수집을 눌러보세요.</p> : jobs.map(job => <JobCard key={job.id} job={job} onToggleFavorite={toggleFavorite} />)}
    </section>
  </main>;
}
