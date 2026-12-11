# Obsidian Bases (.base) 볼트 정책 레퍼런스

`base` 스킬이 지키는 vault 정책과 로컬에서 확인한 지식만 담아요. 일반 `.base` 문법(view 종류, formulas, summaries, 정렬 저장 형식, 함수 목록)은 공식 `obsidian-bases` 스킬(`claude plugin install obsidian@obsidian-skills`)과 [Bases syntax](https://obsidian.md/help/bases/syntax)·[Functions](https://obsidian.md/help/bases/functions)가 기준이에요. 공식 스킬이 없어도 이 문서의 최소 문법과 예시만으로 `base` 스킬은 동작해요.

- **재검증**: 2026-10-01 공식 문서 대조로 `property.` 접두어 오류를 바로잡았어요 (#760).
- **갱신 규칙**: Obsidian이 `.base` 스키마를 바꾸면 아래 템플릿을 맞추고 `base` 스킬의 템플릿 YAML도 함께 고쳐요.

## 정책 보충

절차와 정책 본문(new-file-only, type 가드를 최상위 `and`에 두기, `note.<key>` 참조, 정렬 생략)은 `base` 스킬이 소유해요. 여기에는 스킬에 없는 근거만 둬요.

- **type opt-in 근거**: `type:` 없는 노트(다이어리·책 노트·자유 폴더)는 claude-kit 관리 대상이 아니라서 뷰에서 invisible이어야 해요 (v4 §2.2).
- **사용자 `status`**: #480에서 폐기한 것은 내장 상태 머신이지 사용자 속성 조회가 아니에요. 사용자가 명시한 값으로 비교할 수 있어요.
- **대괄호 표기**: `note["status-since"]` 규칙은 식 문법에서 끌어낸 것이고 실제 앱으로 검증하지 않았어요. 한글 이름이 대괄호를 요구한다는 근거는 없어요.

## 최소 필터 문법

공식 스킬이 없을 때 `base` 스킬이 쓰는 범위예요. #760에서 공식 문서와 대조했어요. 이보다 넓은 문법은 공식 스킬이나 [Bases syntax](https://obsidian.md/help/bases/syntax)를 따라요.

| 패턴 | 예시 |
|------|------|
| 동등·값 비교 | `'note.type == "capture"'`, `'track != null'` |
| 존재 확인 | `file.hasProperty("type")` |
| 폴더·태그 | `file.inFolder("sources")`, `file.hasTag("book")` |
| 날짜 | `'file.mtime > now() - "14d"'` (`now()`·`today()`·`date("2024-12-01")`, 단위 `y`/`M`/`d`/`w`/`h`/`m`/`s`) |
| 결합 | `and:`·`or:`·`not:` + 하위 목록, 또는 식 안의 `&&`·`||` |

비교식은 YAML이 다르게 읽지 않도록 작은따옴표로 감싸요. 정렬은 뷰의 `sort:` 아래 `- property: <key>` + `direction: ASC|DESC`예요. `order`는 표시 컬럼 순서일 뿐 행 정렬이 아니에요.

## 빌트인 템플릿 3종

각 필터는 B층 폴더 분할(v5 §5: 원문 `sources/`, 내가 쓴 것 `notes/`)과 정렬되고 `file.hasProperty("type")` 가드를 포함해요. status machine은 #480에서 폐기돼 필터 조건에서 빠졌어요.

### sources — sources/ 전체 (원문 그대로 보관한 자료)

```yaml
filters:
  and:
    - file.inFolder("sources")
    - file.hasProperty("type")
views:
  - type: table
    name: "Sources"
    order:
      - file.name
      - type
      - created
    sort:
      - property: created
        direction: DESC
```

### notes — notes/ 전체 (내가 쓴 서술, created 최신순)

```yaml
filters:
  and:
    - file.inFolder("notes")
    - file.hasProperty("type")
views:
  - type: table
    name: "Notes"
    order:
      - file.name
      - type
      - tags
      - created
    sort:
      - property: created
        direction: DESC
```

### recent — 최근 저장한 것 전체 (폴더 무관)

```yaml
filters:
  and:
    - file.hasProperty("type")
views:
  - type: table
    name: "Recent"
    order:
      - file.name
      - type
      - tags
      - created
    sort:
      - property: created
        direction: DESC
```

## 커스텀 입력과 네 사용 사례 (#762)

**`!= null`과 `hasProperty`는 바꿔 쓰지 않아요.** 네 예시의 `track != null` / `related != null`은 **값 비교**이고, `file.hasProperty(...)`는 키 존재 확인이에요. 누락·명시적 null·빈 문자열의 세부 의미는 공식 문서만으로 같다고 단정하지 말고 실제 앱에서 확인해야 해요(미검증). type opt-in은 언제나 `file.hasProperty("type")`예요.

네 예시는 사용자가 확인한 이슈 조건을 그대로 써요.

### 업무 항목 전체

자연어: `/base work 업무 항목: track이 null이 아닌 것`. 플래그: `/base work --filter 'track != null'`.

```yaml
filters:
  and:
    - 'file.hasProperty("type")'
    - 'track != null'
views:
  - type: table
    name: "업무 항목 전체"
    order:
      - file.name
      - track
```

### 오래 안 움직인 것

자연어: `/base waiting status가 대기 또는 진행중인 것을 status_since 오름차순으로`. 플래그: `/base waiting --filter '(status == "대기" || status == "진행중")' --sort 'status_since:ASC'`. 문자열 OR 또는 아래 재귀 OR는 같은 조건이며, type 가드가 OR 밖에 있어야 해요.

```yaml
filters:
  and:
    - 'file.hasProperty("type")'
    - or:
        - 'status == "대기"'
        - 'status == "진행중"'
views:
  - type: table
    name: "오래 안 움직인 것"
    order:
      - file.name
      - status
      - status_since
    sort:
      - property: status_since
        direction: ASC
```

완료·보류 등의 값은 위 두 값에 해당하지 않아 제외돼요. `status_since`가 없는 행도 상태 조건을 만족하면 포함하며, 누락값 위치와 동률 순서는 Obsidian 동작에 따라요.

### 산출물 없는 것

자연어: `/base no-output output_at이 "없음"인 것`. 플래그: `/base no-output --filter 'output_at == "없음"'`. 속성 누락을 문자열 “없음”과 같다고 추측하지 않아요.

```yaml
filters:
  and:
    - 'file.hasProperty("type")'
    - 'output_at == "없음"'
views:
  - type: table
    name: "산출물 없는 것"
    order:
      - file.name
      - output_at
```

### 업무별 문서

자연어: `/base work-docs related가 null이 아닌 문서`. 플래그: `/base work-docs --filter 'related != null'`. 이 예시에 특정 업무 값이나 그룹화를 임의로 추가하지 않아요.

```yaml
filters:
  and:
    - 'file.hasProperty("type")'
    - 'related != null'
views:
  - type: table
    name: "업무별 문서"
    order:
      - file.name
      - related
```

## 파일명 규칙

pre-write-guard `notes/` 패턴이 `^[a-z0-9][a-z0-9-]*(-v[0-9]+)?\.(md|base)$`로 `.base`를 허용해요 (#118). 경로·kebab-case·`-vN` 충돌 규칙은 `base` 스킬 절차가 소유해요.
