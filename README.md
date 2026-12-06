# 기여의 파도 · Contribution Tides

내가 소유한 공개 GitHub 저장소의 활동을 목판화풍 바다로 그립니다. 최근 일주일 동안 커밋과 PR을 많이 작성할수록 가운데 파도가 높이 솟습니다.

![최근 52주 동안의 공개 커밋과 PR을 그린 파도](./tides.svg)

## 물결 읽기

- 카드 왼쪽에는 최근 364일 동안 작성한 공개 커밋과 PR의 수를 표시합니다.
- 큰 파도의 높이는 오늘을 포함한 최근 7일의 합계에 따라 달라집니다. 활동이 적은 날에도 기본 물결은 남습니다.
- 아래의 점 하나는 활동이 없는 일주일입니다. 활동이 있는 주에는 물결이 생기며, 같은 카드에서 높은 물결일수록 활동이 많습니다. 주간 높이에는 로그 눈금을 씁니다.
- 각 저장소의 기본 브랜치에서 내 GitHub 계정이 작성자로 연결된 커밋과 내가 연 PR을 읽습니다. 커밋이 기록된 시각과 PR 생성 시각을 UTC로 집계합니다. 같은 커밋 SHA는 한 번만 셉니다. GitHub 기여 캘린더는 이슈와 리뷰 등도 세므로 두 합계는 다를 수 있습니다.

## 내 프로필에 걸기

1. 이 저장소를 개인 계정으로 포크하고 Actions 탭에서 워크플로를 활성화합니다.
2. **Update contribution tides → Run workflow**를 실행합니다. 저장소 소유자의 데이터로 `tides.svg`를 생성합니다.
3. 프로필 저장소(`아이디/아이디`)의 README에 아래 줄을 넣습니다. `USERNAME`과 저장소 이름을 포크 경로에 맞게 바꿉니다.

```markdown
[![최근 52주간의 공개 활동을 그린 파도](https://raw.githubusercontent.com/USERNAME/contribution-tides/main/tides.svg)](https://github.com/USERNAME/contribution-tides)
```

이후 매일 한국 시간 오전 8시 23분에 갱신하도록 예약되어 있습니다. 실행 시간은 GitHub Actions 대기열에 따라 달라집니다. 워크플로는 저장소 기본 토큰을 사용합니다.

## 로컬 실행

Python 3.9 이상과 로그인한 GitHub CLI가 필요합니다. 저장소 루트에서 실행합니다.

```sh
python3 tides.py WEB-0 --output tides.svg
```
