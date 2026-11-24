# AI 팀플: Claude 4개 이어달리기

같은 주문서(`ORDER.md`)를 Claude 모델 4개한테 주고, 게임 하나를 이어서 만들게 했어요.
앞사람이 만든 `game/index.html`을 받아 한 번씩 고치고 `RELAY.md`에 메모를 남기고 넘겨요. 순서만 바꿔서 두 번 돌렸어요.

| 판 | 순서 | 시간 합 | 토큰 합 |
|---|---|---|---|
| forward | Haiku → Sonnet → Opus → Fable | 23분 37초 | 337,532 |
| reverse | Fable → Opus → Sonnet → Haiku | 17분 9초 | 336,014 |

단계별 숫자는 각 폴더의 `STATS.md`, 주자별 메모는 `RELAY.md`에 있어요(모델이 쓴 그대로, 대시만 쉼표로 바꿈).

## 실행

각 단계 파일을 크롬에서 열면 돼요. 주소 끝에 `?auto`를 붙이면 혼자 플레이해요.

```
forward/1_haiku.html?auto
reverse/1_fable.html?auto
```

Three.js r128을 jsdelivr에서 받아서 인터넷이 필요해요.

## 녹화

`rec_game.mjs`는 페이지 시계를 가짜로 바꿔서 한 프레임씩 넘기며 찍어요. 실시간 캡처는 컴퓨터가 느리면 끊기는데, 이렇게 하면 모든 단계를 같은 조건으로 찍을 수 있어요.

```
node rec_game.mjs forward/1_haiku.html f1.mp4 ff.txt 40 6 24
```

인자 순서: 게임 파일, 출력 mp4, ffmpeg 경로를 적은 텍스트 파일, 시작 초, 길이 초, fps. 크롬과 ffmpeg가 있어야 하고(크롬 위치가 다르면 환경변수 `CHROME`), Node 22 이상에서 돌려요.

## 한계

한 번씩만 돌린 결과예요. 다시 돌리면 다른 게임이 나와요. "첫 설계를 큰 모델이 하면 낫다"는 이 실험 한 번에서 본 것이에요.
