# Taiwan Business Name Index

This public repository builds a compact `統一編號 → 營業人名稱` index from the
Taiwan Ministry of Finance's public **全國營業（稅籍）登記資料集**.

Only these two government-published fields are included in the generated site:

- 8-digit business tax ID (`統一編號`)
- registered business name (`營業人名稱`)

No customer data, payment data, email address, phone number, order number,
credential, or private application source is accepted or published by this
repository.

## Published format

The index is split by the first three digits of the tax ID:

```text
data/769.json
```

Each partition is a compact JSON object:

```json
{"12345678":"範例股份有限公司"}
```

`data/meta.json` records the source, generation time, source date, and entry
count. The site is rebuilt daily by GitHub Actions; generated data is deployed
as a Pages artifact and is not committed to Git history.

## Data source and attribution

資料提供機關：財政部財政資訊中心

資料集：[全國營業（稅籍）登記資料集](https://data.gov.tw/dataset/9400)

原始檔：<https://eip.fia.gov.tw/data/BGMOPEN1.zip>

資料依「政府資料開放授權條款－第 1 版」使用：
<https://data.gov.tw/license>

## Source-code license

The build and test source code is released under the MIT License. The generated
government data remains subject to the government open-data license above.
