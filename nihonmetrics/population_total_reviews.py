"""Protected #16 owner-attested decisions for four exact numeric facts.

No observations, raw source bytes, translation approvals or publication grants.
The reviewed scope literals are copied verbatim from the immutable reviewed
metadata checkpoint. No caller-supplied approvals or network access.
See docs/POPULATION-TOTALS-REVIEW-V1.md for receipt, limits and expiry.
"""

KEY = ("demographics.estimates.total", "1")
REVIEWER = "Amir Hossein Alikhah Mishamandani"
# Actual UTC date (review occurred 2027-01-01 08:16:24 JST).
REVIEWED = "2026-12-31"
# Administrative 90-day expiry, not an owner-specified date.
EXPIRES = "2027-03-31"
EVIDENCE_URL = "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8267865131"

# Full scope equality remains mandatory in rights.check_source.
RIGHTS_SCOPES = {'000032191042': {'api_credit': None,
                  'citation': 'Statistics Bureau of Japan, Population Estimates, Table 1, e-Stat file '
                              '000032191042, catalog edition 2022-04-15, '
                              'https://www.e-stat.go.jp/stat-search/files?page=1&layout=dataset&toukei=00200524&tstat=000000090001&cycle=7&tclass1=000001011679&stat_infid=000032191042&toukei_kind=6&tclass2val=0, '
                              'accessed 2026-12-31 JST.',
                  'coverage': '{"adapter":"estat-pop-total-000032191042-v1","coverage":{"breaks":[{"period":"2021","reason":"First '
                              'selected 2020 Population Census-base annual edition; no prior period or '
                              'historical comparison '
                              'admitted."}],"earliest":"2021","gaps":[],"latest":"2021"},"interpretation":{"canonical_meaning":{"dataset":["demographics","official_candidate","選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。",{"codes":["JP"],"level":"national","system":"nihonmetrics.jp","version":"candidate-post1972-v1"},{"calendar":"gregorian","frequency":"annual","grain":"annual","period_basis":"point"},["demographics.estimates.total.period","demographics.estimates.total.geography"],{"states":["observed","missing","unknown","suppressed","not_available","not_applicable"],"zero_is_missing":false}],"fields":[{"datatype":"string","definition_ja":"全国（候補コード、原典目録の全国区分）。","id":"demographics.estimates.total.geography","name":"geography","role":"geography","unit":"code"},{"datatype":"string","definition_ja":"暦年・10月1日現在。","id":"demographics.estimates.total.period","name":"period","role":"period","unit":"period"},{"datatype":"string","definition_ja":"数値セルを観測。他の状態には原典根拠が必要。","id":"demographics.estimates.total.state","name":"state","role":"state","unit":"code"},{"datatype":"integer","definition_ja":"選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。","id":"demographics.estimates.total.value","name":"value","role":"value","unit":"person"}],"indicators":[{"definition_ja":"選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。","id":"demographics.estimates.total.count","measure":{"basis":null,"denominator":null,"kind":"count","methodology_id":"demographics.method.estimates.candidate","methodology_ja":"人口推計の公表総数。国勢調査基準と補間補正を含む。版と境界は別途記録。","population_definition_ja":"全国の総人口、全年齢、男女計。","population_id":"demographics.population.total","unit":"person"},"state_field":"demographics.estimates.total.state","value_field":"demographics.estimates.total.value"}]},"evidence_url":"https://www.e-stat.go.jp/stat-search/files?page=1&layout=dataset&toukei=00200524&tstat=000000090001&cycle=7&tclass1=000001011679&stat_infid=000032191042&toukei_kind=6&tclass2val=0","geography_ja":"全国（原典目録の表分類。JPはNihonMetricsの候補コード、A10/D10との同一視なし）。","meaning_sha256":"ba201423216d8f83c1922e8967f6bf16023e6fdabaddff1381a3546dc0602cf8","methodology_ja":"2020年国勢調査確定人口に基づく各年10月1日現在の人口推計の当該公表版。第１表のK10のみ。後続補間補正・2025年基準への更新と混同しない。","population_scope_ja":"総人口・男女計・全年齢"},"profile_sha256":"692140cf0d02f57ae4572f212ee297dc9811fedb874a5ff758473c2a3244ca59","series_gaps":[],"units":{"demographics.estimates.total.count":{"factor":1000,"source_unit":"thousand_person"}}}',
                  'gaps': '[]',
                  'license': 'e-Stat-GJSTU-2.0',
                  'publisher': 'Statistics Bureau, Ministry of Internal Affairs and Communications',
                  'released': '2022-04-15',
                  'retrieved': '2026-12-30T23:05:24Z',
                  'revision': 'estat-000032191042-2022-04-15',
                  'route': 'download',
                  'snapshot_sha256': 'e9c6b78e11e9977da04b488a9ff0bd779aee85fefcb66c288d5a6ecf2e9459d7',
                  'source_url': 'https://www.e-stat.go.jp/stat-search/files?page=1&layout=dataset&toukei=00200524&tstat=000000090001&cycle=7&tclass1=000001011679&stat_infid=000032191042&toukei_kind=6&tclass2val=0',
                  'table_id': '000032191042',
                  'terms_revision': 'e-Stat GJSTU 2.0 (2016-01-29), factual data exception; Bureau PDL1.0 '
                                    '(2025-03-07)',
                  'terms_sha256': '1c2398fe2ca621e1354ea374fefd7120ffaa312ccf804f0d5d245023f430e337',
                  'terms_url': 'https://www.e-stat.go.jp/en/terms-of-use',
                  'transformation': 'Processed by NihonMetrics: only the factual numeric cell 第１表!K10 '
                                    '(national total population, all ages, both sexes); scale integer thousand '
                                    'persons to persons by 1000, retaining source precision and edition. No '
                                    'other cells, raw workbook, protected expression, interpolation or new '
                                    'rounding in public output. Independent, no government endorsement.'},
 '000040045487': {'api_credit': None,
                  'citation': 'Statistics Bureau of Japan, Population Estimates, Table 1, e-Stat file '
                              '000040045487, catalog edition 2023-04-12, '
                              'https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040045487, '
                              'accessed 2026-12-31 JST.',
                  'coverage': '{"adapter":"estat-pop-total-000040045487-v1","coverage":{"breaks":[],"earliest":"2022","gaps":[],"latest":"2022"},"interpretation":{"canonical_meaning":{"dataset":["demographics","official_candidate","選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。",{"codes":["JP"],"level":"national","system":"nihonmetrics.jp","version":"candidate-post1972-v1"},{"calendar":"gregorian","frequency":"annual","grain":"annual","period_basis":"point"},["demographics.estimates.total.period","demographics.estimates.total.geography"],{"states":["observed","missing","unknown","suppressed","not_available","not_applicable"],"zero_is_missing":false}],"fields":[{"datatype":"string","definition_ja":"全国（候補コード、原典目録の全国区分）。","id":"demographics.estimates.total.geography","name":"geography","role":"geography","unit":"code"},{"datatype":"string","definition_ja":"暦年・10月1日現在。","id":"demographics.estimates.total.period","name":"period","role":"period","unit":"period"},{"datatype":"string","definition_ja":"数値セルを観測。他の状態には原典根拠が必要。","id":"demographics.estimates.total.state","name":"state","role":"state","unit":"code"},{"datatype":"integer","definition_ja":"選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。","id":"demographics.estimates.total.value","name":"value","role":"value","unit":"person"}],"indicators":[{"definition_ja":"選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。","id":"demographics.estimates.total.count","measure":{"basis":null,"denominator":null,"kind":"count","methodology_id":"demographics.method.estimates.candidate","methodology_ja":"人口推計の公表総数。国勢調査基準と補間補正を含む。版と境界は別途記録。","population_definition_ja":"全国の総人口、全年齢、男女計。","population_id":"demographics.population.total","unit":"person"},"state_field":"demographics.estimates.total.state","value_field":"demographics.estimates.total.value"}]},"evidence_url":"https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040045487","geography_ja":"全国（原典目録の表分類。JPはNihonMetricsの候補コード、A10/D10との同一視なし）。","meaning_sha256":"ba201423216d8f83c1922e8967f6bf16023e6fdabaddff1381a3546dc0602cf8","methodology_ja":"2020年国勢調査確定人口に基づく各年10月1日現在の人口推計の当該公表版。第１表のK10のみ。後続補間補正・2025年基準への更新と混同しない。","population_scope_ja":"総人口・男女計・全年齢"},"profile_sha256":"51eff92bf6ff337fa7e288c2bf7d4df0d6ac3fc88dea6a989e29eb2ab9b28af5","series_gaps":[],"units":{"demographics.estimates.total.count":{"factor":1000,"source_unit":"thousand_person"}}}',
                  'gaps': '[]',
                  'license': 'e-Stat-GJSTU-2.0',
                  'publisher': 'Statistics Bureau, Ministry of Internal Affairs and Communications',
                  'released': '2023-04-12',
                  'retrieved': '2026-12-30T23:05:30Z',
                  'revision': 'estat-000040045487-2023-04-12',
                  'route': 'download',
                  'snapshot_sha256': 'a534c0468e3ea6f337c844fa6aa516ffaf355dc51e763a5b1c49f5aca48cda6c',
                  'source_url': 'https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040045487',
                  'table_id': '000040045487',
                  'terms_revision': 'e-Stat GJSTU 2.0 (2016-01-29), factual data exception; Bureau PDL1.0 '
                                    '(2025-03-07)',
                  'terms_sha256': '1c2398fe2ca621e1354ea374fefd7120ffaa312ccf804f0d5d245023f430e337',
                  'terms_url': 'https://www.e-stat.go.jp/en/terms-of-use',
                  'transformation': 'Processed by NihonMetrics: only the factual numeric cell 第１表!K10 '
                                    '(national total population, all ages, both sexes); scale integer thousand '
                                    'persons to persons by 1000, retaining source precision and edition. No '
                                    'other cells, raw workbook, protected expression, interpolation or new '
                                    'rounding in public output. Independent, no government endorsement.'},
 '000040166025': {'api_credit': None,
                  'citation': 'Statistics Bureau of Japan, Population Estimates, Table 1, e-Stat file '
                              '000040166025, catalog edition 2024-04-12, '
                              'https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040166025, '
                              'accessed 2026-12-31 JST.',
                  'coverage': '{"adapter":"estat-pop-total-000040166025-v1","coverage":{"breaks":[],"earliest":"2023","gaps":[],"latest":"2023"},"interpretation":{"canonical_meaning":{"dataset":["demographics","official_candidate","選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。",{"codes":["JP"],"level":"national","system":"nihonmetrics.jp","version":"candidate-post1972-v1"},{"calendar":"gregorian","frequency":"annual","grain":"annual","period_basis":"point"},["demographics.estimates.total.period","demographics.estimates.total.geography"],{"states":["observed","missing","unknown","suppressed","not_available","not_applicable"],"zero_is_missing":false}],"fields":[{"datatype":"string","definition_ja":"全国（候補コード、原典目録の全国区分）。","id":"demographics.estimates.total.geography","name":"geography","role":"geography","unit":"code"},{"datatype":"string","definition_ja":"暦年・10月1日現在。","id":"demographics.estimates.total.period","name":"period","role":"period","unit":"period"},{"datatype":"string","definition_ja":"数値セルを観測。他の状態には原典根拠が必要。","id":"demographics.estimates.total.state","name":"state","role":"state","unit":"code"},{"datatype":"integer","definition_ja":"選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。","id":"demographics.estimates.total.value","name":"value","role":"value","unit":"person"}],"indicators":[{"definition_ja":"選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。","id":"demographics.estimates.total.count","measure":{"basis":null,"denominator":null,"kind":"count","methodology_id":"demographics.method.estimates.candidate","methodology_ja":"人口推計の公表総数。国勢調査基準と補間補正を含む。版と境界は別途記録。","population_definition_ja":"全国の総人口、全年齢、男女計。","population_id":"demographics.population.total","unit":"person"},"state_field":"demographics.estimates.total.state","value_field":"demographics.estimates.total.value"}]},"evidence_url":"https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040166025","geography_ja":"全国（原典目録の表分類。JPはNihonMetricsの候補コード、A10/D10との同一視なし）。","meaning_sha256":"ba201423216d8f83c1922e8967f6bf16023e6fdabaddff1381a3546dc0602cf8","methodology_ja":"2020年国勢調査確定人口に基づく各年10月1日現在の人口推計の当該公表版。第１表のK10のみ。後続補間補正・2025年基準への更新と混同しない。","population_scope_ja":"総人口・男女計・全年齢"},"profile_sha256":"e1fb394da0802c7bc49983caecd6755e86ee18f6d90e9c6e5712b8eba3d0b22f","series_gaps":[],"units":{"demographics.estimates.total.count":{"factor":1000,"source_unit":"thousand_person"}}}',
                  'gaps': '[]',
                  'license': 'e-Stat-GJSTU-2.0',
                  'publisher': 'Statistics Bureau, Ministry of Internal Affairs and Communications',
                  'released': '2024-04-12',
                  'retrieved': '2026-12-30T23:05:37Z',
                  'revision': 'estat-000040166025-2024-04-12',
                  'route': 'download',
                  'snapshot_sha256': '41ebfd9d982e9a3598fe476411fb54da8ded5c9a49cc540f866d9e10a71a42fe',
                  'source_url': 'https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040166025',
                  'table_id': '000040166025',
                  'terms_revision': 'e-Stat GJSTU 2.0 (2016-01-29), factual data exception; Bureau PDL1.0 '
                                    '(2025-03-07)',
                  'terms_sha256': '1c2398fe2ca621e1354ea374fefd7120ffaa312ccf804f0d5d245023f430e337',
                  'terms_url': 'https://www.e-stat.go.jp/en/terms-of-use',
                  'transformation': 'Processed by NihonMetrics: only the factual numeric cell 第１表!K10 '
                                    '(national total population, all ages, both sexes); scale integer thousand '
                                    'persons to persons by 1000, retaining source precision and edition. No '
                                    'other cells, raw workbook, protected expression, interpolation or new '
                                    'rounding in public output. Independent, no government endorsement.'},
 '000040268910': {'api_credit': None,
                  'citation': 'Statistics Bureau of Japan, Population Estimates, Table 1, e-Stat file '
                              '000040268910, catalog edition 2025-04-14, '
                              'https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040268910, '
                              'accessed 2026-12-31 JST.',
                  'coverage': '{"adapter":"estat-pop-total-000040268910-v1","coverage":{"breaks":[],"earliest":"2024","gaps":[],"latest":"2024"},"interpretation":{"canonical_meaning":{"dataset":["demographics","official_candidate","選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。",{"codes":["JP"],"level":"national","system":"nihonmetrics.jp","version":"candidate-post1972-v1"},{"calendar":"gregorian","frequency":"annual","grain":"annual","period_basis":"point"},["demographics.estimates.total.period","demographics.estimates.total.geography"],{"states":["observed","missing","unknown","suppressed","not_available","not_applicable"],"zero_is_missing":false}],"fields":[{"datatype":"string","definition_ja":"全国（候補コード、原典目録の全国区分）。","id":"demographics.estimates.total.geography","name":"geography","role":"geography","unit":"code"},{"datatype":"string","definition_ja":"暦年・10月1日現在。","id":"demographics.estimates.total.period","name":"period","role":"period","unit":"period"},{"datatype":"string","definition_ja":"数値セルを観測。他の状態には原典根拠が必要。","id":"demographics.estimates.total.state","name":"state","role":"state","unit":"code"},{"datatype":"integer","definition_ja":"選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。","id":"demographics.estimates.total.value","name":"value","role":"value","unit":"person"}],"indicators":[{"definition_ja":"選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。","id":"demographics.estimates.total.count","measure":{"basis":null,"denominator":null,"kind":"count","methodology_id":"demographics.method.estimates.candidate","methodology_ja":"人口推計の公表総数。国勢調査基準と補間補正を含む。版と境界は別途記録。","population_definition_ja":"全国の総人口、全年齢、男女計。","population_id":"demographics.population.total","unit":"person"},"state_field":"demographics.estimates.total.state","value_field":"demographics.estimates.total.value"}]},"evidence_url":"https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040268910","geography_ja":"全国（原典目録の表分類。JPはNihonMetricsの候補コード、A10/D10との同一視なし）。","meaning_sha256":"ba201423216d8f83c1922e8967f6bf16023e6fdabaddff1381a3546dc0602cf8","methodology_ja":"2020年国勢調査確定人口に基づく各年10月1日現在の人口推計の当該公表版。第１表のK10のみ。後続補間補正・2025年基準への更新と混同しない。","population_scope_ja":"総人口・男女計・全年齢"},"profile_sha256":"b987c7122880240b94d8d21954b9b5a388d37322116ec76ee322930b910a8e1e","series_gaps":[],"units":{"demographics.estimates.total.count":{"factor":1000,"source_unit":"thousand_person"}}}',
                  'gaps': '[]',
                  'license': 'e-Stat-GJSTU-2.0',
                  'publisher': 'Statistics Bureau, Ministry of Internal Affairs and Communications',
                  'released': '2025-04-14',
                  'retrieved': '2026-12-30T23:05:52Z',
                  'revision': 'estat-000040268910-2025-04-14',
                  'route': 'download',
                  'snapshot_sha256': '56b725e4c6c139bba15241a1654c2ebaf83728095be24d1b2cf45c367a1fa50e',
                  'source_url': 'https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040268910',
                  'table_id': '000040268910',
                  'terms_revision': 'e-Stat GJSTU 2.0 (2016-01-29), factual data exception; Bureau PDL1.0 '
                                    '(2025-03-07)',
                  'terms_sha256': '1c2398fe2ca621e1354ea374fefd7120ffaa312ccf804f0d5d245023f430e337',
                  'terms_url': 'https://www.e-stat.go.jp/en/terms-of-use',
                  'transformation': 'Processed by NihonMetrics: only the factual numeric cell 第１表!K10 '
                                    '(national total population, all ages, both sexes); scale integer thousand '
                                    'persons to persons by 1000, retaining source precision and edition. No '
                                    'other cells, raw workbook, protected expression, interpolation or new '
                                    'rounding in public output. Independent, no government endorsement.'}}

# Decision A: four individually scoped, factual-only rights reviews, and
# permission to combine those four facts; excludes the rest of each workbook.
RIGHTS_REVIEWS = {
    KEY: {
        ident: {
            "status": "approved",
            "reviewer": REVIEWER,
            "reviewed": REVIEWED,
            "expires": EXPIRES,
            "exceptions": "cleared",
            "evidence_url": EVIDENCE_URL,
            "redistribution": True,
            "adaptation": True,
            "compatible": True,
            "scope": scope,
        }
        for ident, scope in RIGHTS_SCOPES.items()
    }
}

# Decision B: independent human review of the automated preparation, not
# a second person or an asserted independent GitHub PR reviewer.
PLAN_REVIEWS = {
    KEY: {
        "contract": "2.0.0",
        "classification": "official_candidate",
        "manifest_sha256": "c6e2374e564288373e572028bbdc1a4bd443805802640f6396d376be05eba8fe",
        "semantic_sha256": "3cf9146e88c3b0dec66ad3de7462ecf7056b9b37595ee8dac7b43c9915ce0c5e",
        "status": "approved",
        "reviewer": REVIEWER,
        "evidence_url": EVIDENCE_URL,
        "reviewed": REVIEWED,
        "expires": EXPIRES,
        "rationale": (
            "Owner reviewed the exact four original annual October 1 editions, "
            "national all-age both-sex total K10 only, source thousand-person "
            "precision retained by integer scaling, no inferred values, "
            "exact source mapping and version, four-observation official PDF parity "
            "and deterministic candidate artifacts. No historical comparison, "
            "join, translation or public release approval."
        ),
    }
}
