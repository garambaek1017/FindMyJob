"use client";

export default function JobCard({ job, onToggleFavorite, onToggleApplied, showApplication = false }) {
  const tags = JSON.parse(job.matched_keywords || "[]");
  const applied = job.application_status === "applied";

  return <article className={applied ? "job-card applied" : "job-card"}>
    <button
      className={job.is_favorite ? "heart active" : "heart"}
      aria-label={job.is_favorite ? "관심 공고에서 제거" : "관심 공고로 저장"}
      title={job.is_favorite ? "관심 공고에서 제거" : "관심 공고로 저장"}
      onClick={() => onToggleFavorite(job)}
    >{job.is_favorite ? "♥" : "♡"}</button>
    <div className="source">{job.source}</div>
    <div className="job-main">
      <h2>{job.title}</h2>
      <p>{job.company} · {job.location || "지역 미표기"} · {job.experience}</p>
      <div className="tags">
        {job.beginner_score >= 5 && <span className="recommended">AI 입문 추천</span>}
        {tags.map(tag => <span key={tag}>{tag}</span>)}
      </div>
    </div>
    <div className="job-side">
      <span>{job.deadline || "마감일 미표기"}</span>
      <a href={job.url} target="_blank" rel="noreferrer">원문 보기 ↗</a>
      {showApplication && <label className={applied ? "application-check checked" : "application-check"}>
        <input type="checkbox" checked={applied} onChange={() => onToggleApplied(job)} />
        <span>{applied ? "지원 완료" : "미지원"}</span>
      </label>}
    </div>
  </article>;
}

