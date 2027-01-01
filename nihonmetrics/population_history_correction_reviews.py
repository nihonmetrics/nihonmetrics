"""Exact owner A/B attestation for the corrected historical stage only.

Literal source scope copied from the independently checked private bundle;
no observation values, source bytes, C/D reviews, or public admission.
See docs/POPULATION-HISTORY-JA-CORRECTION-REVIEW.md.
"""

KEY = ("demographics.estimates.historical.jacorrected", "1")
SOURCE = "bureau-2024np-table2"
# Public repository owner handle; transcribed response, not peer review.
REVIEWER = "AmirHosseinAlikhahMishamandani"
# Actual owner response: 2027-01-01T04:33:55Z (13:33:55 JST).
REVIEWED = "2027-01-01"
# Conservative administrative expiry, no later than prior A/B.
EXPIRES = "2027-03-31"
EVIDENCE_URL = "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8275039144"
STAGE_SHA = "1b040844be73ae1b1262bda86bb5bc3726d7d3c8afad1d50ab4eb02c06b0428a"
SEMANTIC_SHA = "9843a15aaf7a81d12e3a74cbf82f50812692566125239a0a3c2b00d9ce788456"
MAPPING_SHA = "bcc3aa685b9715fa16d8f18a95fc5b345b52a6f99a12357f409ae244a6098045"
SCOPE_SHA = "4ab62852c33006dc20ad099063daeb65f47c8710130be16e25716d9101c3469f"

# A: separately reviewed exact rights scope for the new identity.
RIGHTS_SCOPE = {'api_credit': None,
 'citation': 'Statistics Bureau of Japan, Population Estimates as of October 1, 2024, Summary, Table 2, p. 2, '
             'published 2025-04-14, https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2, '
             'accessed 2027-01-01 JST.',
 'coverage': '{"adapter":"bureau-pop-history-2024np-table2-v1-ja-corrected","coverage":{"breaks":[{"period":"2000","reason":"Table '
             '2 note 5: Population Census benchmark, not an annual '
             'estimate."},{"period":"2001","reason":"Transition from census benchmark to estimates; separate '
             'base/adjustment regime. No automatic comparison across '
             'boundary."},{"period":"2005","reason":"Table 2 note 5: Population Census benchmark, not an '
             'annual estimate."},{"period":"2006","reason":"Transition from census benchmark to estimates; '
             'separate base/adjustment regime. No automatic comparison across '
             'boundary."},{"period":"2010","reason":"Table 2 note 5: Population Census benchmark, not an '
             'annual estimate."},{"period":"2011","reason":"Transition from census benchmark to estimates; '
             'separate base/adjustment regime. No automatic comparison across '
             'boundary."},{"period":"2015","reason":"Table 2 note 5: Population Census benchmark, not an '
             'annual estimate."},{"period":"2016","reason":"Transition from census benchmark to estimates; '
             'separate base/adjustment regime. No automatic comparison across '
             'boundary."},{"period":"2020","reason":"Table 2 note 5: Population Census benchmark, not an '
             'annual estimate."},{"period":"2021","reason":"Transition from census benchmark to estimates; '
             'separate base/adjustment regime. No automatic comparison across '
             'boundary."}],"earliest":"2000","gaps":[],"latest":"2024"},"interpretation":{"canonical_meaning":{"dataset":["demographics","official_candidate","2025年4月公表の2024年人口推計時系列表における各年10月1日現在の全国総人口（全年齢・男女計）。国勢調査人口と補間補正推計値を含む。各年当初公表版を連結した系列ではない。",{"codes":["JP"],"level":"national","system":"nihonmetrics.jp","version":"candidate-2000-2024-v1"},{"calendar":"gregorian","frequency":"annual","grain":"annual","period_basis":"point"},["demographics.estimates.historical.jacorrected.period","demographics.estimates.historical.jacorrected.geography"],{"states":["observed","missing","unknown","suppressed","not_available","not_applicable"],"zero_is_missing":false}],"fields":[{"datatype":"string","definition_ja":"公表された表の対象範囲は全国。JPは変換時に付与した候補コードであり、PDFの原表にある項目ではない。","id":"demographics.estimates.historical.jacorrected.geography","name":"geography","role":"geography","unit":"code"},{"datatype":"string","definition_ja":"暦年・10月1日現在。","id":"demographics.estimates.historical.jacorrected.period","name":"period","role":"period","unit":"period"},{"datatype":"string","definition_ja":"数値セルを観測。他の状態には原典根拠が必要。","id":"demographics.estimates.historical.jacorrected.state","name":"state","role":"state","unit":"code"},{"datatype":"integer","definition_ja":"2025年4月公表の2024年人口推計時系列表における各年10月1日現在の全国総人口（全年齢・男女計）。国勢調査人口と補間補正推計値を含む。各年当初公表版を連結した系列ではない。","id":"demographics.estimates.historical.jacorrected.value","name":"value","role":"value","unit":"person"}],"indicators":[{"definition_ja":"2025年4月公表の2024年人口推計時系列表における各年10月1日現在の全国総人口（全年齢・男女計）。国勢調査人口と補間補正推計値を含む。各年当初公表版を連結した系列ではない。","id":"demographics.estimates.historical.jacorrected.count","measure":{"basis":null,"denominator":null,"kind":"count","methodology_id":"demographics.method.estimates.historical","methodology_ja":"2024年人口推計の表2に公表された総数。注5の国勢調査人口、2020年までの補間補正とその後の推計を区別する。","population_definition_ja":"全国の総人口、全年齢、男女計。","population_id":"demographics.population.total","unit":"person"},"state_field":"demographics.estimates.historical.jacorrected.state","value_field":"demographics.estimates.historical.jacorrected.value"}]},"evidence_url":"https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2","geography_ja":"全国（表の対象範囲。JPは変換で付与する候補識別子）。","meaning_sha256":"18813d36936a593937e0ccc6b014e18d8384feb92f16d4d3fa496eb23f01e161","methodology_ja":"表2の10月1日現在人口のみ。注5の国勢調査人口と各年の人口推計、2020年までの補間補正を区別。別の年齢別原表、出生・死亡・出入国列を使用しない。","population_scope_ja":"総人口（全年齢・男女計）"},"profile_sha256":"724590958ac6073a80d3db561592819170102fcef75b44b835f14c44ce3b599f","series_gaps":[],"units":{"demographics.estimates.historical.jacorrected.count":{"factor":1000,"source_unit":"thousand_person"}}}',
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
 'transformation': 'Processed by NihonMetrics: selected only factual 10月１日現在人口 totals from Table 2; converted '
                   'integer thousand persons to persons (precision 1000); preserved census markers and '
                   'publication vintage. No other columns, PDF, graphics, third-party material, interpolation '
                   'or added precision. Independent, no government endorsement.'}

RIGHTS_REVIEWS = {
    KEY: {
        SOURCE: {
            "status": "approved",
            "reviewer": REVIEWER,
            "reviewed": REVIEWED,
            "expires": EXPIRES,
            "exceptions": "cleared",
            "evidence_url": EVIDENCE_URL,
            # Eligibility of selected facts only; no authority to publish.
            "redistribution": True,
            "adaptation": True,
            "compatible": True,
            "scope": RIGHTS_SCOPE,
        },
    },
}

# B: exact corrected mapping and meaning, with unchanged facts and provenance.
PLAN_REVIEWS = {
    KEY: {
        "contract": "2.0.0",
        "classification": "official_candidate",
        "manifest_sha256": STAGE_SHA,
        "semantic_sha256": SEMANTIC_SHA,
        "status": "approved",
        "reviewer": REVIEWER,
        "evidence_url": EVIDENCE_URL,
        "reviewed": REVIEWED,
        "expires": EXPIRES,
        "rationale": (
            "Owner selected Reviewed and approve updated A and B on the exact "
            "corrected historical candidate: attributed same 25 Table 2 factual cells, "
            "corrected authoritative Japanese national-geography meaning and candidate JP code, "
            "revised mapping/IDs, unchanged facts, source precision and April 2025 vintage, "
            "five census benchmarks and ten methodology boundaries. Staging only; "
            "no C public quality, D translation approval, additional years, joins or comparisons."
        ),
    },
}
