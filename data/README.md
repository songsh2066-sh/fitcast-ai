# data

사진 원본과 생성 그림은 저장소에 넣지 않는다(`.gitignore`). 출처 기록만 커밋한다.

| 폴더·파일 | 내용 | 커밋 |
| --- | --- | --- |
| `photos/<종류>/` | 옷 사진 원본 (Unsplash·Pexels 무료 사진 50장 + 직접 찍은 사진). 종류 폴더: outer, top, bottom, dress, shoes, accessory | 안 함 |
| `generated/` | AI 모델 6명, 착장 그림 (Colab에서 생성, 20~21일차) | 안 함 |
| `credits.csv` | 사진마다 출처 주소, 작가, 라이선스 | 함 |

## 사진 고르는 기준 (PRD v1.4 14장)

- Unsplash 또는 Pexels의 무료 사진만 쓴다. 구글 검색 이미지는 쓰지 않는다.
- 옷 한 벌이 잘 보이는 사진. 얼굴이나 큰 상표 로고가 보이는 사진은 뺀다.
- 남성복, 여성복, 원피스, 신발, 겉옷이 고르게 들어가게 고른다.
- 받은 파일 이름을 바꾸지 말고 종류 폴더에 넣은 뒤 `cd backend && python -m scripts.build_credits`를 실행하면, 파일 이름에서 사진 주소와 작가를 뽑아 `credits.csv`를 만든다. 그 밖의 이름은 직접 찍은 사진(author `self`)으로 적는다.
