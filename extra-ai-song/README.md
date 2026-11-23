# 번외: 내 PC로 노래 만들기

영상: [조금 이상해도 괜찮아 | AI로 만든 노래](https://youtu.be/dfwss4vZOII)

- 곡: [ACE-Step 1.5](https://github.com/ace-step/ACE-Step-1.5) (코드·가중치 MIT, 상업 사용 가능)
- 가사: Claude
- 돌린 곳: RTX 3070 8GB, 윈도우

## 돌리기

1. ACE-Step 1.5를 설치합니다 (저장소 README 순서대로, 모델 약 10GB).
2. 이 폴더의 `make_song.py`와 `lyrics_example.txt`를 ACE-Step-1.5 폴더에 복사합니다.
3. 실행합니다.

```bash
uv run python make_song.py "dreamy K-pop R&B house, warm husky alto female vocal, deep house bassline, 120 bpm" lyrics_example.txt --seed 7 --lm
```

윈도우에서 글자가 깨지며 멈추면 먼저 `set PYTHONIOENCODING=utf-8`을 실행합니다.

## 잰 숫자 (2026-11-23, 60초 곡)

| | 불러오기 | 곡 하나 | 그래픽카드 |
|---|---|---|---|
| 기본 | 5초 | 4초 | 7.3GB |
| `--lm` (구조를 먼저 짬) | 60~140초 | 73~79초 | 8GB 거의 다 |

- `--seed` 숫자만 바꿔도 다른 곡이 나옵니다. 서너 개 뽑아 듣고 고르는 게 가장 확실합니다.
- `--lm`은 설명에 적은 빠르기를 스스로 바꾸기도 합니다 (118이라고 적었는데 100으로 만듦).
- 잘 된 장르: K팝 댄스 팝, 알앤비, 잔잔한 곡. 잘 안 된 장르: 랩, EDM 드롭.
- 8GB에서는 한 번 실행에 곡 하나만 됩니다. 이어서 만들면 메모리가 부족했습니다.

## 올릴 때

- 유튜브: "변경되었거나 합성된 콘텐츠"를 예로 둡니다.
- 가수 이름, 남의 곡 제목, 남의 가사를 넣지 않습니다.
