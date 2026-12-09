# FindMyJob

- 게임잡·잡코리아·사람인·리멤버의 개발 채용공고를 모아 개인 PC에 저장하는 로컬 대시보드입니다. 
- 별도 DB 서버 대신 `data/jobs.db` SQLite 파일을 사용합니다.

## 구조

```mermaid
flowchart LR
    U["사용자 · 브라우저"] -->|"공고 조회 · 수집 요청"| F["Next.js 프론트엔드<br/>localhost:3000"]
    F -->|"REST API"| B["FastAPI 백엔드<br/>localhost:8000"]
    B --> C["공고 수집기"]
    C --> G["게임잡"]
    C --> J["잡코리아"]
    C --> S["사람인"]
    C --> R["리멤버"]
    B <-->|"공고 · 관심 · 지원 상태"| D[("SQLite<br/>data/jobs.db")]
```

```text
FindMyJob/
├─ backend/                 FastAPI API, 수집기, SQLite 처리
│  ├─ main.py              API 엔드포인트
│  ├─ collectors.py        사이트별 공고 수집
│  ├─ db.py                저장·조회·정렬
│  ├─ deadlines.py         마감일 판별
│  └─ config.py            검색 기본값과 수집 설정
├─ frontend/                Next.js 화면
│  └─ app/                 전체·관심 공고 페이지와 컴포넌트
├─ data/jobs.db             로컬 데이터베이스 (Git 제외)
├─ start-job-radar.bat      Windows 통합 실행 파일
└─ reset-job-radar-data.bat 수집 데이터 초기화 파일
```

## 가장 쉬운 실행 방법 (Windows)

아무것도 설치되어 있지 않은 Windows 10/11 PC에서는 아래 순서대로 진행하세요. 인터넷 연결이 필요합니다.

### 1. 프로젝트 내려받기

Git을 설치하지 않아도 다음 방법으로 받을 수 있습니다.

1. 이 GitHub 저장소 위쪽의 **Code** 버튼을 누릅니다.
2. **Download ZIP**을 선택합니다.
3. 내려받은 ZIP 파일을 마우스 오른쪽 버튼으로 클릭하고 **압축 풀기**를 선택합니다.
4. 압축을 푼 `FindMyJob` 폴더를 엽니다.

Git이 이미 설치되어 있다면 **Code** 메뉴에 표시되는 저장소 주소로 복제해도 됩니다.

### 2. Python 설치

1. [Python Windows 다운로드 페이지](https://www.python.org/downloads/windows/)를 엽니다.
2. Python 3.11 이상의 **Windows installer (64-bit)**를 내려받아 실행합니다.
3. 설치 화면에 **Add Python to PATH**가 표시되면 반드시 선택하고 설치를 완료합니다.
4. 설치 확인을 위해 새 명령 프롬프트를 열고 다음 명령 중 하나를 실행합니다.

```bat
python --version
```

```bat
py --version
```

둘 중 하나에서 `Python 3.11` 이상의 버전이 표시되면 준비가 끝난 것입니다.

### 3. Node.js 설치

1. [Node.js 다운로드 페이지](https://nodejs.org/en/download)를 엽니다.
2. **LTS** 버전(Node.js 20 이상)의 Windows 설치 파일을 내려받아 기본 설정으로 설치합니다.
3. 새 명령 프롬프트에서 다음 명령으로 설치를 확인합니다.

```bat
node --version
npm --version
```

두 명령 모두 버전이 표시되면 준비가 끝난 것입니다. 설치 직후 명령을 찾지 못하면 열려 있던 명령 프롬프트를 닫고 새로 여세요.

### 4. 프로젝트 실행

1. 앞에서 압축을 푼 `FindMyJob` 폴더를 엽니다.
2. `start-job-radar.bat`을 더블클릭합니다.
3. 첫 실행에는 Python 가상환경과 필요한 패키지를 자동으로 설치하므로 잠시 기다립니다.
4. `Job Radar API`와 `Job Radar Web`이라는 두 개의 서버 창이 열립니다.
5. 설치와 실행이 끝나면 기본 브라우저에서 `http://localhost:3000`이 자동으로 열립니다.

대시보드를 사용하는 동안 두 서버 창을 닫지 마세요. 사용을 끝낼 때는 두 창을 닫으면 됩니다.

### 5. 다음 실행부터

다음부터는 `start-job-radar.bat`만 다시 더블클릭하면 됩니다. 이미 설치된 가상환경과 패키지를 재사용하므로 첫 실행보다 빠르게 시작됩니다.

### 수집 데이터 초기화

모든 수집 공고, 관심 공고, 지원 상태를 삭제하려면 실행 중인 API·Web 서버 창을 먼저 닫고 `reset-job-radar-data.bat`을 더블클릭하세요. 확인 질문에서 `Y`를 선택하면 `data/jobs.db`와 SQLite 보조 파일을 삭제합니다. 이후 `start-job-radar.bat`을 실행하면 새로운 빈 데이터베이스가 자동으로 생성됩니다.

> [!WARNING]
> 초기화한 데이터는 복구할 수 없습니다. 필요한 정보가 있다면 `data/jobs.db`를 다른 위치에 복사해 백업한 후 실행하세요.

> [!IMPORTANT]
> `start-job-radar.bat`이 Python이나 Node.js 자체를 설치하지는 않습니다. 두 프로그램이 설치되어 있지 않으면 다운로드 주소를 보여주고 종료합니다.

배치 파일이 자동으로 처리하는 작업은 다음과 같습니다.

1. 설치된 Node.js와 Python을 확인합니다.
2. `backend/.venv`가 없으면 Python 가상환경을 생성합니다.
3. 백엔드 패키지와 프론트엔드 패키지를 설치합니다.
4. 가상환경의 Python 경로로 FastAPI 서버를 실행합니다.
5. Next.js 개발 서버를 실행하고 브라우저에서 대시보드를 엽니다.

## 실행에 필요한 구성 요소

### PC에 미리 설치할 프로그램

| 구성 요소 | 권장 버전 | 용도 | 필수 여부 |
|---|---:|---|---|
| Windows | 10 이상 | `start-job-radar.bat` 실행 | 배치 파일 사용 시 필수 |
| [Python](https://www.python.org/downloads/windows/) | 3.11 이상 | FastAPI 백엔드와 공고 수집기 실행 | 필수 |
| [Node.js](https://nodejs.org/en/download) | 20 이상 LTS | Next.js 프론트엔드 실행 | 필수 |
| 웹 브라우저 | 최신 버전 | 대시보드 사용 | 필수 |
| Git | 최신 버전 | 저장소 복제와 버전 관리 | 저장소를 복제할 때만 필요 |

- Python을 설치할 때 Windows 설치 화면의 **Add Python to PATH** 옵션을 선택하면 편리합니다.
- Node.js를 설치하면 프로젝트에서 사용하는 `npm`도 함께 설치됩니다.
- `start-job-radar.bat`은 Python과 Node.js의 설치 여부를 확인하지만, 프로그램 자체를 설치하지는 않습니다.

### 첫 실행 때 자동으로 구성되는 항목

| 항목 | 설치 위치 | 설명 |
|---|---|---|
| Python 가상환경 | `backend/.venv` | 프로젝트 전용 Python 실행 환경 |
| Python 패키지 | `backend/.venv` 내부 | FastAPI, Uvicorn, Requests, Beautiful Soup 등 |
| Node.js 패키지 | `frontend/node_modules` | Next.js, React 등 |
| SQLite 데이터베이스 | `data/jobs.db` | 수집 공고, 관심 공고, 지원 상태 저장 |

이 항목들은 모두 로컬에 생성되며 `.gitignore`에 의해 Git 저장소에는 올라가지 않습니다.

### 사용 포트

| 주소 | 역할 |
|---|---|
| `http://127.0.0.1:8000` | FastAPI 백엔드 API |
| `http://localhost:3000` | Next.js 대시보드 |

3000번 또는 8000번 포트를 다른 프로그램이 사용 중이면 해당 프로그램을 종료한 뒤 다시 실행해야 합니다.

## 조건

- 키워드: 화면에서 직접 입력(최대 10개, 쉼표 또는 줄바꿈 구분)
- 지역: 화면에서 서울·경기 중 하나 이상 선택(기본값: 서울)
- 경력: 경력 무관
- 용도: 개인용

## 지역별 공고 수집

공고를 수집하기 전에 화면의 **수집 지역**에서 원하는 지역을 선택하세요.

| 서울 | 경기 | 수집 범위 |
|---|---|---|
| 체크 | 해제 | 서울 공고만 수집 |
| 해제 | 체크 | 경기 공고만 수집 |
| 체크 | 체크 | 서울과 경기 공고를 함께 수집 |
| 해제 | 해제 | 수집하지 않고 지역 선택 안내 표시 |

- `경기도`는 자동으로 `경기`로 인식합니다.
- `경기 성남시`, `경기 수원시 영통구` 같은 세부 지역도 경기 공고로 처리합니다.
- 서울과 경기를 함께 선택해도 같은 사이트의 동일 공고는 한 번만 저장합니다.
- 선택 지역은 공고 수집 버튼을 누를 때 적용됩니다.

### 저장된 공고를 지역별로 보기

목록 위의 **전 지역 / 서울 / 경기** 버튼은 새로 수집하지 않고 SQLite에 이미 저장된 공고만 필터링합니다. 수집 지역 체크박스와 저장 공고 지역 필터는 서로 독립적으로 동작합니다.

- **전 지역**: 저장된 서울·경기 공고를 모두 표시
- **서울**: 저장된 서울 공고만 표시
- **경기**: 저장된 경기 공고만 표시
- 지역 버튼과 사이트 버튼을 함께 선택하면 두 조건을 모두 만족하는 공고만 표시

## 실행

Python 3.11+와 Node.js 20+가 필요합니다.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed.py
uvicorn main:app --reload
```

새 터미널에서:

```powershell
cd frontend
npm install
npm run dev
```

브라우저에서 `http://localhost:3000`을 엽니다. 샘플 데이터가 필요 없으면 `python seed.py`를 생략하세요.

## 수집기 주의사항

- 낮은 빈도와 개인 사용을 전제로 하며 기본 요청 간격은 0.8초입니다.
- 로그인, CAPTCHA, 접근 제한을 우회하지 않습니다.
- 각 사이트의 이용약관과 robots.txt를 직접 확인한 뒤 사용하세요.
- 사이트 HTML이나 검색 주소가 바뀌면 `backend/collectors.py`의 사이트별 파서를 조정해야 합니다.
- 원문 전체를 복제하지 않고 검색에 필요한 최소 메타데이터와 원문 링크만 저장합니다.
- `새 공고 수집`은 검색결과의 페이지를 순차적으로 확인하므로 보통 2~5분 정도 걸립니다.
- 페이지 수와 요청 간격은 `backend/config.py`에서 조절할 수 있습니다.

## API

- `GET /api/jobs?q=&source=&location=`: 저장된 공고 조회 및 지역 필터
- `POST /api/collect`: 키워드와 선택 지역으로 네 사이트 수집 실행
- `GET /api/config`: 검색 키워드와 선택 가능한 지역 조회
- `GET /api/health`: 상태 확인

`POST /api/collect` 요청 예시:

```json
{
  "keywords": ["백엔드 개발자", "Node.js"],
  "locations": ["서울", "경기"]
}
```
