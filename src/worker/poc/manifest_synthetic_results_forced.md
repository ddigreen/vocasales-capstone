# PoC results

Model: faster-whisper small int8 CPU; language: forced from manifest (mixed = auto)

| Language | Clips | Corpus WER | Target | Pass |
|---|---|---|---|---|
| kk | 3 | 65.2% | <= 30% | no |
| mixed | 3 | 63.0% | report only | - |
| ru | 3 | 5.9% | <= 25% | yes |

Median real-time factor: 0.465 (target <= 1.0; pass: True)
Planted objections detected and anchored: 0.5714285714285714 (target >= 0.9; pass: False)
Same detector on the manual reference transcripts: 1.0
Items outside the expected category (false detections): 1
Total audio: 40.1 s in 9 clips
All segment timestamps valid: True

| Clip | Lang | Detected | RTF | WER | Hypothesis | Objections (evidence s) |
|---|---|---|---|---|---|---|
| ru1 | ru | ru | 0.305 | 18% | Здравствуйте, я посмотрел ваши предложения, но для нас это слишком дорого. | price [3.68, 5.0] |
| ru2 | ru | ru | 0.312 | 0% | Давайте вернемся к этому вопросу позже, сейчас у нас закрывается квартал. | timing [0.0, 4.08] |
| ru3 | ru | ru | 0.273 | 0% | Хорошо, отправьте договор до пятницы, и мы назначим встречу на следующей неделе. | timing [3.68, 5.48] |
| kk1 | kk | kk | 0.465 | 62% | Салиметсіз бей үсінысыңыз ұнады, бірақ баға бізге құм ба. | price [0.0, 4.0] |
| kk2 | kk | kk | 0.49 | 67% | Қазір вақыт жоқ, келесайда хабарла сайық. | none |
| kk3 | kk | kk | 0.432 | 67% | бізге бұл жиға жетемейс, бізге басқа кумпаниявар. | none |
| mx1 | mixed | kk | 0.594 | 100% | Қасыны шақсы, нул тенаде анас ұсуқая женелдің барма. | none |
| mx2 | mixed | ru | 0.57 | 57% | Давайте созвонимся в пятницу Мин директор Минсю Илесимин. | none |
| mx3 | mixed | ru | 0.546 | 30% | Бездее уже есть система у конкурента, Сондртан пока не нужна. | competitor [0.0, 4.24] |
