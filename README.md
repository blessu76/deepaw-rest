# Deepaw · Dig Deep, Little Mole

`deepaw.ipe.rest` 정적 웹사이트입니다. 12개 언어의 소개·플레이 안내·제작 저널·개인정보처리방침·이용약관을 `public/`에 생성합니다. 게임 아트가 정해지기 전까지 첫 화면은 교체 가능한 임시 그래픽입니다.

```sh
python3 scripts/kit_lock.py check
python3 scripts/build_site.py
scripts/check.sh
python3 -m http.server --bind 127.0.0.1 --directory public 8000
```

`content/journal/`의 글은 `ipe_web_kit.journal`이 12개 언어판과 각 판의 Iris 카피 검수자·날짜를 확인한 뒤 발행할 수 있습니다. 검수되지 않은 초안은 사이트에 나타나지 않습니다.

## GitHub Pages

`public/`은 빌드 후 커밋하는 정적 산출물입니다. Pages 배포 워크플로는 `workflow_dispatch`로만 실행되도록 준비되어 있습니다. 기본 브랜치 반영 뒤 저장소 설정에서 GitHub Actions를 배포 원본으로 선택하고 `deepaw.ipe.rest`를 맞춤 도메인으로 지정하면 됩니다. DNS CNAME은 `blessu76.github.io`를 가리키며 `public/CNAME`에도 도메인이 있습니다. 이 저장소에서는 Pages 활성화나 배포를 실행하지 않았습니다.
