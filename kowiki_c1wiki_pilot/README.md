# 한국어 위키백과 분류 집계

이 스크립트는 Wikimedia 한국어 위키백과의 pages-articles1 덤프를 내려받고 MD5 체크섬을 확인한 뒤, 일반 문서의 위키 문법에서 분류 링크만 찾아 분류별 문서 수를 집계합니다.

한 페이지에 같은 분류 링크가 여러 번 있어도 한 페이지로 셉니다. 본문을 정제하거나 표본 데이터를 저장하지 않고, 프로젝트 domain/subdomain으로 분류를 매핑하지 않습니다.

## 실행

Python 3.10 이상에서 프로젝트 루트 기준으로 실행합니다.

    python .\kowiki_c1wiki_pilot\collect_kowiki_sample.py

덤프와 체크섬 목록은 work/kowiki_c1wiki_pilot/에 저장합니다. 분류명과 페이지 수는 outputs/kowiki_c1wiki_pilot/wikipedia_category_counts.csv에 저장합니다. 옵션으로 --dump, --download-dir, --output을 지정할 수 있습니다. Python 표준 라이브러리만 사용합니다.
