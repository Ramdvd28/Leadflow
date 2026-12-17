Input SHA256 `dc75e6dc73db57d0498dbb19bb409ae17c454c7510e838d583e6031494c6fb1b`

30 conversations, 38 turns and 12 expected new invitations.

|System|Budget|Timeline|TP|FP|FN|Review|Booking handoff|Model calls|Mean ms|p95 ms|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Original + Qwen|29/38 (76.3%)|34/38 (89.5%)|11|3|1|4|1|35|686.3|938.9|
|New rules|35/38 (92.1%)|34/38 (89.5%)|11|0|1|10|1|0|2.4|4.4|
|New + Qwen|35/38 (92.1%)|34/38 (89.5%)|10|0|2|11|1|35|658.1|988.7|
|Original rules control|29/38 (76.3%)|34/38 (89.5%)|12|3|0|3|1|0|2.4|3.1|

## Formatting sensitivity

Secondary counts ignore case and trailing commas only. Exact matches above remain primary.

- Original + Qwen — budget 30/38, timeline 34/38
- New rules — budget 35/38, timeline 34/38
- New + Qwen — budget 35/38, timeline 34/38
- Original rules control — budget 30/38, timeline 34/38

## Disagreements and shared misses

Each cell shows budget / timeline / action / score. The expected action only specifies whether to send a new invitation. A dash means unknown.

|Case.turn|Expected|Original + Qwen|New rules|New + Qwen|Original rules control|
|---|---|---|---|---|---|
|lf_09.1|₹65k / this week / yes|₹2 lakh / this week / invite / Hot|₹65k / this week / invite / Hot|₹65k / this week / invite / Hot|₹2 lakh / this week / invite / Hot|
|lf_11.1|— / next week / no|INR 42000, / next week / follow / Warm|— / next week / review / Cold|— / next week / review / Cold|INR 42000, / next week / follow / Warm|
|lf_12.1|— / next month / no|INR 30000 / next month / follow / Warm|— / next month / review / Cold|— / next month / review / Cold|INR 30000 / next month / follow / Warm|
|lf_13.1|INR 97000 / next quarter / no|INR 97000 / next week / invite / Hot|INR 97000 / — / review / Cold|INR 97000 / — / review / Cold|INR 97000 / next week / invite / Hot|
|lf_14.1|INR 88000 / — / no|INR 88000 / 8 days / invite / Hot|INR 88000 / — / review / Cold|INR 88000 / — / review / Cold|INR 88000 / 8 days / invite / Hot|
|lf_15.1|— / 10 days / no|INR 110000 / 10 days / invite / Hot|— / 10 days / review / Cold|— / 10 days / review / Cold|INR 110000 / 10 days / invite / Hot|
|lf_18.1|₹72k / jaldi / yes|₹1 lakh / jaldi / review / Cold|₹72k / jaldi / invite / Hot|₹72k / jaldi / review / Cold|₹1 lakh / jaldi / invite / Hot|
|lf_19.1|— / — / no|₹85000 / — / follow / Warm|₹85000 / — / follow / Warm|₹85000 / — / follow / Warm|₹85000 / — / follow / Warm|
|lf_20.1|USD 1900 / next year / no|USD 1900, / next year / follow / Warm|USD 1900 / next year / follow / Warm|USD 1900 / next year / follow / Warm|USD 1900, / next year / follow / Warm|
|lf_22.2|— / this week / no|INR 140000 / this week / review / Hot|INR 140000 / this week / review / Hot|INR 140000 / this week / review / Hot|INR 140000 / this week / review / Hot|
|lf_23.2|INR 78000 / 6 days / yes|INR 78000 / 6 days / invite / Hot|INR 78000 / — / review / Cold|INR 78000 / — / review / Cold|INR 78000 / 6 days / invite / Hot|
|lf_26.1|INR 65000 / — / no|INR 65000 / — / follow / Warm|INR 65000 / — / review / Cold|INR 65000 / — / review / Cold|INR 65000 / — / follow / Warm|
|lf_27.1|INR 83000 / tomorrow / no|— / — / review / Cold|— / — / review / Cold|— / — / review / Cold|— / — / review / Cold|
|lf_30.2|USD 4200 / — / no|USD 4200 / next month / follow / Warm|USD 4200 / next month / follow / Warm|USD 4200 / next month / follow / Warm|USD 4200 / next month / follow / Warm|

### Original + Qwen

- Budget misses — lf_09.1, lf_11.1, lf_12.1, lf_15.1, lf_18.1, lf_19.1, lf_20.1, lf_22.2, lf_27.1
- Timeline misses — lf_13.1, lf_14.1, lf_27.1, lf_30.2
- Correct invites — lf_01.1, lf_02.1, lf_03.1, lf_09.1, lf_16.1, lf_21.2, lf_22.1, lf_23.2, lf_24.2, lf_25.1, lf_29.1
- Incorrect invites — lf_13.1, lf_14.1, lf_15.1
- Missed invites — lf_18.1
- Reviews — lf_07.1, lf_18.1, lf_22.2, lf_27.1
- Booking handoffs — lf_25.2

### New rules

- Budget misses — lf_19.1, lf_22.2, lf_27.1
- Timeline misses — lf_13.1, lf_23.2, lf_27.1, lf_30.2
- Correct invites — lf_01.1, lf_02.1, lf_03.1, lf_09.1, lf_16.1, lf_18.1, lf_21.2, lf_22.1, lf_24.2, lf_25.1, lf_29.1
- Incorrect invites — none
- Missed invites — lf_23.2
- Reviews — lf_07.1, lf_11.1, lf_12.1, lf_13.1, lf_14.1, lf_15.1, lf_22.2, lf_23.2, lf_26.1, lf_27.1
- Booking handoffs — lf_25.2

### New + Qwen

- Budget misses — lf_19.1, lf_22.2, lf_27.1
- Timeline misses — lf_13.1, lf_23.2, lf_27.1, lf_30.2
- Correct invites — lf_01.1, lf_02.1, lf_03.1, lf_09.1, lf_16.1, lf_21.2, lf_22.1, lf_24.2, lf_25.1, lf_29.1
- Incorrect invites — none
- Missed invites — lf_18.1, lf_23.2
- Reviews — lf_07.1, lf_11.1, lf_12.1, lf_13.1, lf_14.1, lf_15.1, lf_18.1, lf_22.2, lf_23.2, lf_26.1, lf_27.1
- Booking handoffs — lf_25.2

### Original rules control

- Budget misses — lf_09.1, lf_11.1, lf_12.1, lf_15.1, lf_18.1, lf_19.1, lf_20.1, lf_22.2, lf_27.1
- Timeline misses — lf_13.1, lf_14.1, lf_27.1, lf_30.2
- Correct invites — lf_01.1, lf_02.1, lf_03.1, lf_09.1, lf_16.1, lf_18.1, lf_21.2, lf_22.1, lf_23.2, lf_24.2, lf_25.1, lf_29.1
- Incorrect invites — lf_13.1, lf_14.1, lf_15.1
- Missed invites — none
- Reviews — lf_07.1, lf_22.2, lf_27.1
- Booking handoffs — lf_25.2
