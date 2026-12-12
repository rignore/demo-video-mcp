# 편집 프로젝트 템플릿

녹화한 제품 화면이나 코드로 그린 화면을 창·휴대폰 틀에 넣고, 내레이션 문장 단위로 음성과 자막을 배치하는 Remotion 프로젝트다. `create_production_project` tool이 이 폴더를 새 프로젝트로 복사한다.

## 실행

```bash
npm install
npm run studio      # 미리 보기
npm run typecheck   # 렌더 전에 항상 실행
npm run render      # out/video.mp4
```

## 구조

| 경로 | 내용 |
|---|---|
| `src/theme.json` | 색, 글꼴, 해상도, fps, 브랜드 표기. 조직 테마는 이 파일만 바꾼다. |
| `src/theme.ts` | 테마 값과 움직임 함수(`prog`, `steps`, `lerpRect`) |
| `src/ds/` | 공용 부품 |
| `src/scenes/` | 장면. 장면마다 자기 길이를 내보낸다. |
| `src/Video.tsx` | 시나리오의 장면을 순서대로 잇는다. 직접 만든 장면은 여기 `BUILT`에 등록하고, 등록하지 않은 장면은 제목과 자막만 있는 기본 장면(`Draft`)으로 나온다. |
| `scenario.md` | 내레이션과 화면 지시의 원본. 프로젝트 최상위에 둔다. |
| `src/script.json` | 시나리오에서 뽑은 장면별 문장. **생성물이므로 손으로 고치지 않는다.** |
| `src/narration.json` | 문장별 음성 파일과 길이. **생성물이므로 손으로 고치지 않는다.** |
| `src/clips.json` | 가져온 녹화 클립의 크기, 길이, 시점 표시. **생성물이므로 손으로 고치지 않는다.** |
| `public/` | 녹화 영상, 이미지, 음성, 글꼴 |

## 부품

| 부품 | 쓰임 |
|---|---|
| `Stage`, `Layer` | 배경과 글꼴, 960 폭 논리 좌표 |
| `SceneTitle` | 장면 번호와 제목 |
| `ProductWindow` | 창 틀 안의 제품 화면과 확대 |
| `PhoneFrame` | 휴대폰 틀 안의 화면 |
| `Highlight` | 한 영역 강조 |
| `Cover` | 도입·마무리 카드 |
| `Caption` | 화면 아래 자막 |
| `Line`, `Voice` | 내레이션 한 문장의 음성과 자막 |
| `sceneLines`, `placeLines` | 시나리오의 문장을 읽어 차례로 배치한다. 자막 문구를 장면 코드에 다시 적지 않는다. |
| `lineFrames` | 한 문장이 차지하는 프레임 수. 다음 문장의 시작을 계산할 때 쓴다. |
| `makeCue` | 단어 시각 자료가 있을 때 구절로 프레임을 찾는다. |
| `FontGate` | `theme.json`의 글꼴 파일이 로드될 때까지 렌더를 기다린다. |

## 시점을 정하는 규칙

- 문장의 시작은 앞 문장의 끝에서 계산한다(`inAt + lineFrames(...)`). 내레이션에 따라 달라지는 프레임 값을 손으로 적지 않는다.
- `narration.json`에 문장 id가 없으면 `Line`은 음성 없이 자막만 띄우고, 길이는 글자 수로 추정한다. 음성을 합성하기 전에 무음 판으로 구성과 타이밍을 확인할 수 있다.
- 음성을 넣은 뒤에는 같은 코드가 실제 음성 길이를 쓴다.

## 작업 순서

1. `scenario.md`를 쓰고 `validate_production_scenario`로 검사한다. `src/script.json`이 만들어진다.
2. 렌더하면 모든 장면이 기본 장면으로 나온다. 이 무음 판으로 구성과 길이를 확인한다.
3. 장면을 하나씩 `src/scenes/`에 만들고 `BUILT`에 등록한다. 자막 문구는 `sceneLines(번호)`로 읽는다.
4. 무음 판을 확정한 뒤 음성을 넣는다. `src/narration.json`이 채워지면 같은 코드가 실제 음성 길이로 다시 배치된다.

## 테마 바꾸기

`src/theme.json`의 `colors`, `fontFamily`, `brand`를 바꾼다. 글꼴 파일을 쓰려면 `public/`에 넣고 `fontFile`에 파일 이름을 적는다. 장면 코드에 색이나 글꼴을 직접 적지 않는다.
