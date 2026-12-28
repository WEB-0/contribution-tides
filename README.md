# 기여의 파도

가쓰시카 호쿠사이의 파도에 GitHub 활동을 담았습니다. 먼 후지산과 왼쪽 낙관은 자리를 지키고, 앞바다가 먼저 부풀면 파도 끝에서 흰 물보라가 흩어집니다.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="./tides.svg#still">
  <img src="./tides.svg" alt="호쿠사이의 큰 파도가 움직이는 기여 카드. 오른쪽은 공개 저장소 언어 비중, 아래는 52주간의 활동입니다." width="1080">
</picture>

**원작**　가쓰시카 호쿠사이(葛飾北斎), 〈가나가와 해변의 높은 파도 아래〉(神奈川沖浪裏). 『후지산 36경』 중 한 점으로, 약 1830–32년에 제작한 다색 목판화입니다. 메트로폴리탄 미술관 소장 공개 판본 JP1847을 사용했습니다. 파도와 포말의 움직임은 이 프로젝트에서 제작한 각색입니다. [미술관 작품 해설과 원본](https://www.metmuseum.org/art/collection/search/45434)

## 카드 읽기

- **커밋과 PR**은 최근 364일 동안 내가 소유한 공개 저장소에서 작성한 기록입니다. 기본 브랜치에 있는 커밋 중 내 계정이 작성자인 것과 내가 연 PR을 세며, 같은 커밋 SHA는 한 번만 셉니다.
- **큰 파도**는 최근 7일에 활동이 많을수록 크게 움직입니다. 한 주기는 9.6초이며 기기의 ‘동작 줄이기’ 설정을 켜면 원작을 고요하게 볼 수 있습니다.
- **저장소 언어**는 포크를 제외한 내 공개 저장소에서 GitHub가 집계한 현재 언어별 코드 바이트 비중입니다. 상위 네 개를 표시하고 나머지는 ‘기타’로 묶습니다. 언어도 함께 보여주는 아이디어는 다음 프로젝트에서 참고했습니다. [GitHub Profile 3D Contrib](https://github.com/yoshi389111/github-profile-3d-contrib#step-4-add-image-to-readmemd)
- **주간 물결**은 왼쪽부터 오른쪽으로 52주를 보여줍니다. 점은 활동이 없는 주이고, 활동이 많은 주에는 높은 물결이 생깁니다. 높이에는 로그 눈금을 씁니다. 날짜는 UTC 기준입니다.

### 다른 프로젝트에 보낸 PR도 카드에 표시되나요?

카드는 최근 364일 동안 **내 공개 저장소에 내가 연 PR**을 생성일 기준으로 셉니다. 아직 검토 중인 PR도 포함됩니다. 반면 내 포크에서 원본 프로젝트로 보낸 PR은 원본 저장소에 기록되므로 병합돼도 카드에 표시되지 않습니다.

Pull Shark 배지와 비교할 때는 로그인한 GitHub CLI로 **내가 작성한 공개 PR 중 지금까지 병합된 PR**을 따로 확인할 수 있습니다.

```sh
# 모든 공개 저장소에서 병합된 내 PR 수
gh api -X GET search/issues -f q='is:pr is:merged is:public author:@me' -f per_page=1 --jq '.total_count'

# 그중 다른 계정이나 조직의 저장소에 병합된 PR 링크 (최근 생성순 최대 10개)
gh api -X GET search/issues -f q='is:pr is:merged is:public author:@me -user:@me' -f sort=created -f order=desc -f per_page=10 --jq '.items[].html_url'
```

이 검색은 공개 활동만 보여 줍니다. GitHub는 [배지의 세부 지급 기준](https://docs.github.com/en/account-and-profile/reference/profile-reference#earning-achievements)을 공개하지 않습니다.

## 내 프로필에 걸기

1. 이 저장소를 개인 계정으로 포크하고 Actions 탭에서 워크플로를 활성화합니다.
2. **Update contribution tides → Run workflow**를 실행합니다. 저장소 소유자의 데이터로 `tides.svg`를 생성합니다.
3. 프로필 저장소(`아이디/아이디`)의 README에 아래 줄을 넣습니다. `USERNAME`과 저장소 이름을 포크 경로에 맞게 바꿉니다.

```html
<a href="https://github.com/USERNAME/contribution-tides">
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/USERNAME/contribution-tides/main/tides.svg#still">
  <img src="https://raw.githubusercontent.com/USERNAME/contribution-tides/main/tides.svg" alt="호쿠사이의 큰 파도가 움직이는 기여 카드. 오른쪽은 공개 저장소 언어 비중, 아래는 52주간의 활동입니다." width="1080">
</picture>
</a>
```

이후 매일 한국 시간 오전 8시 23분에 갱신하도록 예약되어 있습니다. 실행 시간은 GitHub Actions 대기열에 따라 달라집니다. 워크플로는 저장소 기본 토큰을 사용합니다.

## 로컬 실행

Python 3.9 이상과 로그인한 GitHub CLI가 필요합니다. 저장소 루트에서 아래 명령을 실행하면 GitHub CLI에 로그인한 계정의 공개 활동으로 `tides.svg`를 생성합니다.

```sh
python3 tides.py "$(gh api user --jq .login)" --output tides.svg
```

### 프로젝트별 카드 만들기

수업이나 프로젝트에 속한 공개 저장소만 집계하려면 `--only-repo`에 저장소 이름을 하나씩 적습니다. 아래 예시는 내 계정의 `cards`와 `art`만 합쳐 별도 카드로 저장합니다.

```sh
python3 tides.py "$(gh api user --jq .login)" --only-repo cards --only-repo art --output project.svg
```

선택 범위는 커밋, PR, 언어 비율과 CSV에 모두 적용됩니다. 포크는 언어 비율에서 계속 제외됩니다. 이름은 대소문자를 구분하지 않으며, 한 곳이라도 내 공개 저장소 목록에서 찾을 수 없으면 기존 출력을 유지하고 중단합니다. `--exclude-repo`와 동시에 사용할 수 없습니다.

### 주간 집계를 표로 보기

카드 아래의 물결 52개를 스프레드시트에서 확인하려면 CSV 경로를 함께 지정합니다.

```sh
python3 tides.py "$(gh api user --jq .login)" --output tides.svg --weekly-csv weeks.csv
```

오래된 주부터 한 행씩 시작일과 종료일(UTC), 커밋 수, 연 PR 수, 두 값의 합계를 기록합니다. 각 행은 7일이고 마지막 행은 기본적으로 실행일을 포함합니다. 활동이 없는 주도 0으로 남습니다. CSV에는 저장소 이름이나 개별 커밋·PR 정보가 들어가지 않습니다.

### 날짜별 활동 확인하기

특정 주에 언제 활동이 몰렸는지 살펴보려면 `--weekly-csv` 대신 `--daily-csv`를 사용합니다. 같은 카드에 쓰인 364일을 UTC 날짜, 커밋 수, 연 PR 수, 합계 순으로 저장합니다. 빈 날짜도 0으로 기록하므로 일곱 행씩 더하면 주간 집계와 일치합니다.

```sh
python3 tides.py "$(gh api user --jq .login)" --output tides.svg --daily-csv days.csv
```

### 지난 주말로 집계 마감하기

진행 중인 주를 빼고 비교하려면 마지막 날(UTC)을 직접 지정합니다. 예를 들어 아래 명령은 2026년 12월 20일 일요일까지 52주를 월요일부터 일요일 단위로 묶습니다.

```sh
python3 tides.py "$(gh api user --jq .login)" --through 2026-12-20 --output sunday.svg --weekly-csv sunday.csv
```

종료일은 카드의 날짜, 최근 7일 활동과 CSV에 함께 적용됩니다. 저장소 목록, 기본 브랜치와 언어 비중은 실행 시점의 GitHub 데이터를 사용하므로 과거 프로필 전체를 복원하지는 않습니다.

### 일부 저장소 빼기

자동 생성물이나 미러를 제외할 때는 소유자 없이 저장소 이름만 지정합니다.

```sh
python3 tides.py "$(gh api user --jq .login)" --exclude-repo mirror --exclude-repo .github
```

대소문자를 구분하지 않고 이름이 정확히 일치하는 저장소의 커밋, PR, 언어 데이터를 건너뜁니다. CSV에도 같은 기준을 적용합니다. 다른 저장소에도 있는 커밋은 그 저장소에서 집계될 수 있습니다.

### 인쇄와 문서용 정지 카드

```sh
python3 tides.py "$(gh api user --jq .login)" --still --output paper.svg
```

원작 이미지와 집계는 그대로 두고 물결 필터, 변위 이미지, 포말 애니메이션 생성을 생략합니다. SVG 애니메이션을 지원하지 않는 문서 편집기에도 쓸 수 있습니다. 옵션을 생략하면 기존처럼 기기의 동작 줄이기 설정을 따릅니다.
