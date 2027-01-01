"""Protected #16 owner-attested staging decisions for one historical table.

No official observations, raw source material or public/translation approvals.
The literal scope is copied from the exact reviewed immutable metadata.
See docs/POPULATION-HISTORY-REVIEW-V1.md for attestation, limits and expiry.
"""

KEY = ("demographics.estimates.historical", "1")
SOURCE = "bureau-2024np-table2"
REVIEWER = "Amir Hossein Alikhah Mishamandani"
# Actual UTC date of the owner's 2027-01-01 11:25:02 JST response.
REVIEWED = "2027-01-01"
# Conservative administrative expiry (not specified by the owner).
EXPIRES = "2027-03-31"
EVIDENCE_URL = "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8271125244"

# A: literal exact facts-only scope, not a review inferred from a generator.
RIGHTS_SCOPE = {'api_credit': None,
 'citation': 'Statistics Bureau of Japan, Population Estimates as of October 1, 2024, Summary, '
             'Table 2, p. 2, published 2025-04-14, '
             'https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2, accessed '
             '2027-01-01 JST.',
 'coverage': '{"adapter":"bureau-pop-history-2024np-table2-v1","coverage":{"breaks":[{"period":"2000","reason":"Table '
             '2 note 5: Population Census benchmark, not an annual '
             'estimate."},{"period":"2001","reason":"Transition from census benchmark to '
             'estimates; separate base/adjustment regime. No automatic comparison across '
             'boundary."},{"period":"2005","reason":"Table 2 note 5: Population Census benchmark, '
             'not an annual estimate."},{"period":"2006","reason":"Transition from census '
             'benchmark to estimates; separate base/adjustment regime. No automatic comparison '
             'across boundary."},{"period":"2010","reason":"Table 2 note 5: Population Census '
             'benchmark, not an annual estimate."},{"period":"2011","reason":"Transition from '
             'census benchmark to estimates; separate base/adjustment regime. No automatic '
             'comparison across boundary."},{"period":"2015","reason":"Table 2 note 5: Population '
             'Census benchmark, not an annual estimate."},{"period":"2016","reason":"Transition '
             'from census benchmark to estimates; separate base/adjustment regime. No automatic '
             'comparison across boundary."},{"period":"2020","reason":"Table 2 note 5: Population '
             'Census benchmark, not an annual estimate."},{"period":"2021","reason":"Transition '
             'from census benchmark to estimates; separate base/adjustment regime. No automatic '
             'comparison across '
             'boundary."}],"earliest":"2000","gaps":[],"latest":"2024"},"interpretation":{"canonical_meaning":{"dataset":["demographics","official_candidate","2025年4月公表の2024年人口推計時系列表における各年10月1日現在の全国総人口（全年齢・男女計）。国勢調査人口と補間補正推計値を含む。各年当初公表版を連結した系列ではない。",{"codes":["JP"],"level":"national","system":"nihonmetrics.jp","version":"candidate-2000-2024-v1"},{"calendar":"gregorian","frequency":"annual","grain":"annual","period_basis":"point"},["demographics.estimates.historical.period","demographics.estimates.historical.geography"],{"states":["observed","missing","unknown","suppressed","not_available","not_applicable"],"zero_is_missing":false}],"fields":[{"datatype":"string","definition_ja":"公表表の全国範囲。JPは変換で付与する候補コードで、PDFの原字段ではない。","id":"demographics.estimates.historical.geography","name":"geography","role":"geography","unit":"code"},{"datatype":"string","definition_ja":"暦年・10月1日現在。","id":"demographics.estimates.historical.period","name":"period","role":"period","unit":"period"},{"datatype":"string","definition_ja":"数値セルを観測。他の状態には原典根拠が必要。","id":"demographics.estimates.historical.state","name":"state","role":"state","unit":"code"},{"datatype":"integer","definition_ja":"2025年4月公表の2024年人口推計時系列表における各年10月1日現在の全国総人口（全年齢・男女計）。国勢調査人口と補間補正推計値を含む。各年当初公表版を連結した系列ではない。","id":"demographics.estimates.historical.value","name":"value","role":"value","unit":"person"}],"indicators":[{"definition_ja":"2025年4月公表の2024年人口推計時系列表における各年10月1日現在の全国総人口（全年齢・男女計）。国勢調査人口と補間補正推計値を含む。各年当初公表版を連結した系列ではない。","id":"demographics.estimates.historical.count","measure":{"basis":null,"denominator":null,"kind":"count","methodology_id":"demographics.method.estimates.historical","methodology_ja":"2024年人口推計の表2に公表された総数。注5の国勢調査人口、2020年までの補間補正とその後の推計を区別する。","population_definition_ja":"全国の総人口、全年齢、男女計。","population_id":"demographics.population.total","unit":"person"},"state_field":"demographics.estimates.historical.state","value_field":"demographics.estimates.historical.value"}]},"evidence_url":"https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2","geography_ja":"全国（表の対象範囲。JPは変換で付与する候補識別子）。","meaning_sha256":"a65a75fd7684e2acea510af35d4ca53425b4aa3f519e06534c5faee2a7a7cb5c","methodology_ja":"表2の10月1日現在人口のみ。注5の国勢調査人口と各年の人口推計、2020年までの補間補正を区別。別の年齢別原表、出生・死亡・出入国列を使用しない。","population_scope_ja":"総人口（全年齢・男女計）"},"profile_sha256":"d936c2382e1b74bf51e6e9f8259becc6f2f5e88ddf6004eabadb70c0e5600f7c","series_gaps":[],"units":{"demographics.estimates.historical.count":{"factor":1000,"source_unit":"thousand_person"}}}',
 'gaps': '[]',
 'license': 'PDL-1.0',
 'publisher': 'Statistics Bureau, Ministry of Internal Affairs and Communications',
 'released': '2025-04-14',
 'retrieved': '2027-01-01T01:58:00Z',
 'revision': 'bureau-2024np-2025-04-14-table2',
 'route': 'download',
 'snapshot_sha256': '3031cd2d5347371865f2b816ecc1794244a699a90f8007bfe552c689b9014b5d',
 'source_url': 'https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2',
 'table_id': '2024gaiyou.pdf#page=2/table=2',
 'terms_revision': 'Bureau PDL 1.0 (2025-03-07); factual numeric/simple-table exception',
 'terms_sha256': '603a2e0e74acfffd0e0b7587f8179069be15e384af19386fb7e4d4b4c3fee83b',
 'terms_url': 'https://www.stat.go.jp/info/riyou.html',
 'transformation': 'Processed by NihonMetrics: selected only factual 10月１日現在人口 totals from Table '
                   '2; converted integer thousand persons to persons (precision 1000); preserved '
                   'census markers and publication vintage. No other columns, PDF, graphics, '
                   'third-party material, interpolation or added precision. Independent, no '
                   'government endorsement.'}

RIGHTS_REVIEWS = {
    KEY: {
        SOURCE: {
            "status": "approved",
            "reviewer": REVIEWER,
            "reviewed": REVIEWED,
            "expires": EXPIRES,
            "exceptions": "cleared",
            "evidence_url": EVIDENCE_URL,
            # Rights eligibility only; no authorization to publish.
            "redistribution": True,
            "adaptation": True,
            "compatible": True,
            "scope": RIGHTS_SCOPE,
        },
    },
}

# B: exact mapping, source vintage, precision and explicitly flagged
# census/estimate boundaries. One human owner, not a GitHub peer approval.
PLAN_REVIEWS = {
    KEY: {
        "contract": "2.0.0",
        "classification": "official_candidate",
        "manifest_sha256": "e787b60f49db42241bbd84ab7bc00d2a04e0bfd0dc809581ea7d9d136a4315f2",
        "semantic_sha256": "6f6db1e1a6bad0185099c96a073a75f5fb50c8ab69ff30c1aa2670d484975bcf",
        "status": "approved",
        "reviewer": REVIEWER,
        "evidence_url": EVIDENCE_URL,
        "reviewed": REVIEWED,
        "expires": EXPIRES,
        "rationale": (
            "Owner confirmation A/B for the exact 25 national all-age both-sex October 1 "
            "population-total cells in the Bureau April 2025 publication Table 2, "
            "2000–2024 only. Mapping scales source integer thousand persons by exactly "
            "1000; original precision, edition, census benchmarks and following estimate "
            "transitions retained. No automatic comparison, join, additional source, "
            "public release quality or language review approved."
        ),
    },
}
