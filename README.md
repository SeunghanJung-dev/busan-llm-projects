# Busan LLM Projects

한국어 LLM을 위한 데이터 수집·분석 작업을 담는 저장소입니다.

## 개발 환경 설정

이 저장소는 이미 uv init으로 초기화되어 pyproject.toml과 uv.lock이 포함되어 있습니다. uv init은 새 프로젝트를 처음 만들 때 사용하는 명령이므로, 이 저장소를 받은 뒤에는 다시 실행하지 않습니다.

Windows PowerShell에서 프로젝트 루트로 이동한 다음 의존성과 가상환경을 동기화합니다.

    uv sync

VS Code에서 Python: Select Interpreter를 열어 프로젝트의 .venv\Scripts\python.exe를 선택합니다. 이 저장소의 Python 요구 버전은 pyproject.toml에 정의된 3.12 이상입니다.

## C1-WIKI 분류 집계 실행

프로젝트 루트에서 다음 명령을 실행합니다.

    uv run python .\kowiki_c1wiki_pilot\collect_kowiki_sample.py

스크립트는 한국어 위키백과의 첫 번째 pages-articles 덤프 조각을 내려받아 MD5를 확인하고, 일반 문서에 붙은 위키 분류별 페이지 수를 집계합니다. 덤프는 work/kowiki_c1wiki_pilot/에 저장되며 Git 추적에서 제외됩니다. 결과는 outputs/kowiki_c1wiki_pilot/wikipedia_category_counts.csv에 저장됩니다.

기존 덤프를 쓰려면 --dump, 위치를 변경하려면 --download-dir 및 --output 옵션을 사용할 수 있습니다. 이 집계는 첫 번째 덤프 조각에 대한 결과이며 위키백과 전체의 분포가 아닙니다.
