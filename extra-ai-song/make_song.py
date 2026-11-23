"""내 PC에서 노래 한 곡 만들기 (ACE-Step 1.5, MIT 라이선스).

ACE-Step 1.5 폴더 안에서 실행합니다 (설치: https://github.com/ace-step/ACE-Step-1.5).
    uv run python make_song.py "곡 설명(영어)" lyrics_example.txt --sec 60 --seed 7 --lm

--lm: 작은 언어 모델(5Hz LM 1.7B)이 빠르기·조성·구조를 먼저 짜고 소리를 만든다.
그래픽카드 8GB(RTX 3070)에서 잰 시간: 끄면 곡 하나 4초, 켜면 79초.
"""

import argparse
import time
from pathlib import Path

import torch
from acestep.handler import AceStepHandler
from acestep.inference import GenerationConfig, GenerationParams, generate_music

ap = argparse.ArgumentParser()
ap.add_argument("caption", help="곡 설명 (장르, 악기, 목소리, 빠르기)")
ap.add_argument("lyrics", help="가사 파일 ([verse] [chorus] 같은 구간 표시 포함)")
ap.add_argument("--sec", type=int, default=60)
ap.add_argument("--seed", type=int, default=42, help="숫자를 바꾸면 다른 곡이 나온다")
ap.add_argument("--lang", default="ko")
ap.add_argument("--lm", action="store_true", help="보조 모델로 구조를 먼저 짠다 (느리지만 더 낫다)")
ap.add_argument("--out", default="songs")
a = ap.parse_args()

root = Path.cwd()  # ACE-Step-1.5 폴더
t0 = time.time()
dit = AceStepHandler()
# 8GB에 두 모델을 다 못 올려서, --lm이면 쉬는 모델을 CPU로 내린다
dit.initialize_service(
    project_root=str(root), config_path="acestep-v15-turbo", device="cuda", offload_to_cpu=a.lm
)
llm = None
if a.lm:
    from acestep.llm_inference import LLMHandler

    llm = LLMHandler()
    llm.initialize(
        str(root / "checkpoints"), "acestep-5Hz-lm-1.7B", backend="pt", device="cuda", offload_to_cpu=True
    )
t1 = time.time()

params = GenerationParams(
    caption=a.caption,
    lyrics=Path(a.lyrics).read_text(encoding="utf-8"),
    instrumental=False,
    vocal_language=a.lang,
    duration=a.sec,
    thinking=a.lm,
    use_cot_metas=a.lm,
    use_cot_caption=False,
    use_cot_language=False,
    seed=a.seed,
)
cfg = GenerationConfig(batch_size=1, audio_format="wav", use_random_seed=False, seeds=[a.seed])
res = generate_music(dit, llm, params, cfg, save_dir=str(Path(a.out) / f"s{a.seed}"))

peak = torch.cuda.max_memory_allocated() / 2**30
print(f"불러오기 {t1 - t0:.0f}초, 만들기 {time.time() - t1:.0f}초, 그래픽카드 최대 {peak:.1f}GB")
for audio in res.audios if res.success else []:
    print("파일:", audio["path"])
if not res.success:
    print("실패:", res.error)
