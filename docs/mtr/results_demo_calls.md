# Initial results on the synthetic demo calls

Created by `scripts/evaluate_demo.py` on 02 January 2027. Model: faster-whisper-small-int8, CPU, Darwin arm64.

The team wrote these ten scripts and the keyword rules, and computer voices read the scripts. The numbers show how the prototype behaves. They are not an accuracy estimate for real calls (NFR-4 and NFR-5 need the team recordings).

| Language | Drafts | In the scripts | Found | Missed | False |
|---|---|---|---|---|---|
| ru | objections | 7 | 7 | 0 | 1 |
| mixed | objections | 1 | 0 | 1 | 1 |
| kk | objections | 3 | 1 | 2 | 1 |
| ru | next actions | 7 | 7 | 0 | 0 |
| mixed | next actions | 1 | 0 | 1 | 0 |
| kk | next actions | 2 | 1 | 1 | 0 |

Processing: 37 s for 217 s of audio, 0.17 s per second of audio (NFR-3 target: at most 1.0).

| Call | Language | Length, s | Processing time / length | In the script | Missed | False | Without evidence |
|---|---|---|---|---|---|---|---|
| DEMO-01 | ru | 28 | 0.16 | price, send_info | none | none | 0 |
| DEMO-02 | ru | 25 | 0.15 | competitor, follow_up | none | none | 0 |
| DEMO-03 | ru | 27 | 0.15 | follow_up, timing | none | none | 0 |
| DEMO-04 | ru | 27 | 0.13 | price, send_info | none | none | 0 |
| DEMO-05 | ru | 18 | 0.18 | meeting | none | none | 0 |
| DEMO-06 | ru | 24 | 0.15 | no_need, send_info | none | price | 0 |
| DEMO-07 | mixed | 17 | 0.21 | competitor, send_info | competitor, send_info | no_need | 0 |
| DEMO-08 | kk | 17 | 0.27 | follow_up, price, timing | follow_up, timing | price | 0 |
| LIVE-RU | ru | 22 | 0.15 | competitor, follow_up, price | none | none | 0 |
| LIVE-KK | kk | 11 | 0.28 | follow_up, timing | timing | none | 0 |
