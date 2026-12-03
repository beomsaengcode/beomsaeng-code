# extra-jobs41: AI 엔지니어, 뭘 먼저 공부할까

영상: 범생코드 롱폼 "AI 엔지니어 되려면 뭘 먼저 공부할까" (2026-12-07)

11월에 모은 AI 엔지니어 채용 공고 41건의 필수 기술 칸을 같은 말끼리 묶어 센 결과와, 상위 기술을 내 PC에서 직접 돌린 코드입니다. 공고 원문과 회사별 목록은 올리지 않습니다.

## 필수 기술 칸 (41건)

| 순위 | 기술 | 건수 |
|---|---|---|
| 1 | RAG | 19 |
| 2 | Python | 18 |
| 3 | 에이전트 | 14 |
| 4 | LangChain · 평가 · Docker | 각 8 |
| 8 | 벡터DB | 7 |
| 9 | LangGraph · Kubernetes | 각 6 |
| 11 | AI 코딩 도구 · FastAPI | 각 5 |

## 코드

- `lc_rag.py`: LangChain으로 짠 RAG (Ollama gemma4:e4b + bge-m3, 무료)
- `measure_a.py`: week02 직접 짠 RAG와 LangChain판을 질문 10개로 5번씩 비교 → `a_result.json`
- `app.py` · `Dockerfile` · `requirements.txt`: FastAPI 서버를 Docker 상자로 띄우기
- `measure_b.py`: 상자에 질문 10개 보내고 시간 재기 → `b_result.json`
- `policy.md`: 질문에 쓰는 가상 회사 규정 (week02와 같음)

## 실행

```
pip install -r requirements.txt
LLM_PROVIDER=ollama LLM_MODEL=gemma4:e4b EMBED=ollama python measure_a.py
docker build -t jobs41 . && docker run -p 18765:8000 jobs41
python measure_b.py
```
