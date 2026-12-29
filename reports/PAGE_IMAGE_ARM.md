# Page-image arm (CLIP retrieval + vision reading)

Questions: 65 (bank v5); top-2 pages by CLIP (page images at 80 dpi); vision model `deepseek-flash`.

| outcome | count |
|---|---|
| correct | 16 |
| wrong | 3 |
| declined | 46 |

accuracy: 16/65 = 0.25

| qid | set | pages | outcome | answer |
|---|---|---|---|---|
| L01 | L | [227, 201] | declined |  |
| L02 | L | [136, 203] | correct | The bank earned a net profit of 5,255,815 thousand RMB in 2024. |
| L03 | L | [276, 136] | correct | The Group's bottom line (net profit) for 2024 was RMB 5,255,815 thousa |
| L04 | L | [201, 263] | declined |  |
| L05 | L | [178, 276] | declined |  |
| L06 | L | [178, 136] | correct | Net interest income in 2024 was 15,542,470 thousand RMB. |
| L07 | L | [178, 276] | declined |  |
| L08 | L | [178, 136] | declined |  |
| L09 | L | [276, 227] | correct | The Group's operating income in 2024 was RMB 25,481,569 thousand. |
| L10 | L | [136, 178] | correct | Operating income in 2024 was 25,481,589 thousand Renminbi. |
| L11 | L | [227, 206] | correct | Operating expenses for the Group in 2024 were RMB 10,486,740 thousand. |
| L12 | L | [206, 270] | declined |  |
| L13 | L | [219, 268] | declined |  |
| L14 | L | [219, 195] | declined |  |
| L15 | L | [178, 185] | correct | The Profit before taxation for the Group in 2024 was RMB 5,333,030 tho |
| L16 | L | [178, 185] | correct | Profit before taxation in 2024 was RMB 5,333,030 thousand. |
| L17 | L | [178, 276] | correct | The Income tax expense for the Group in 2024 was 77,215 thousand Renmi |
| L18 | L | [178, 136] | correct | The Income tax expenses in 2024 were 77,215 (in thousands of Renminbi) |
| L19 | L | [227, 201] | declined |  |
| L20 | L | [201, 227] | declined |  |
| L21 | L | [276, 178] | declined |  |
| L22 | L | [136, 178] | declined |  |
| C01 | C | [203, 201] | declined |  |
| C02 | C | [178, 136] | correct | Operating income in 2024 was RMB 25,481,589 thousand. |
| C03 | C | [270, 206] | declined |  |
| C04 | C | [178, 276] | declined |  |
| C05 | C | [136, 265] | declined |  |
| C06 | C | [179, 171] | declined |  |
| C07 | C | [142, 276] | declined |  |
| C08 | C | [219, 268] | correct | The capital adequacy ratio in 2024 was 11.63%. |
| C09 | C | [199, 201] | declined |  |
| C10 | C | [219, 276] | declined |  |
| C11 | C | [183, 180] | correct | Net loans and advances to customers in 2024 were RMB 925,361,742 thous |
| C12 | C | [206, 185] | correct | Total deposits from customers in 2024 were 1,067,561,795 thousand RMB. |
| C13 | C | [219, 276] | declined |  |
| C14 | C | [269, 267] | declined |  |
| PA01 | PA | [179, 209] | declined |  |
| PA02 | PA | [203, 180] | declined |  |
| PA03 | PA | [179, 178] | declined |  |
| PA04 | PA | [180, 203] | declined |  |
| PA05 | PA | [179, 203] | declined |  |
| PA06 | PA | [203, 201] | declined |  |
| PA07 | PA | [203, 220] | declined |  |
| PA08 | PA | [203, 136] | declined |  |
| PA09 | PA | [203, 188] | declined |  |
| PA10 | PA | [276, 219] | declined |  |
| PA11 | PA | [203, 180] | declined |  |
| PA12 | PA | [201, 136] | wrong | Each share earned RMB 0.32 in 2024. |
| PA13 | PA | [276, 203] | declined |  |
| PA14 | PA | [276, 203] | declined |  |
| PA15 | PA | [136, 142] | declined |  |
| PA16 | PA | [203, 193] | declined |  |
| PA17 | PA | [203, 179] | declined |  |
| PA18 | PA | [203, 201] | declined |  |
| PA19 | PA | [178, 268] | declined |  |
| PB01 | PB | [179, 203] | wrong | The bank held RMB 147,663,155 thousand in deposits with the central ba |
| PB02 | PB | [203, 195] | declined |  |
| PB03 | PB | [180, 18] | declined |  |
| PB04 | PB | [179, 209] | declined |  |
| PB05 | PB | [185, 183] | correct | In 2024, personal loans to individual customers totalled RMB 222,027,0 |
| PB06 | PB | [276, 184] | declined |  |
| PB07 | PB | [219, 195] | wrong | The bank's financial investments measured at amortised cost totaled RM |
| PB08 | PB | [178, 276] | declined |  |
| PB09 | PB | [136, 200] | declined |  |
| PB10 | PB | [219, 198] | correct | Property and equipment had a net book value of RMB 3,217,544 thousand  |

## Retrieval ceiling (the reason for the declines)

CLIP page retrieval, 65 questions, checked against the pages whose units hold
the gold number:

| top-k pages | contains gold value |
|---|---|
| 1 | 12/65 |
| 2 | 19/65 |
| 3 | 26/65 |
| 5 | 34/65 |

So with top-2 pages the vision model can at best see the answer for 19 of 65
questions; it answered 16. The limitation is the generic CLIP retriever, not the
vision reader. A document-specific page retriever (e.g. ColPali) would be the
fix; its weights could not be downloaded (HF blocked).
