# adyatithi checks

Guards between [jyotisham/adyatithi](https://github.com/jyotisham/adyatithi) (the festival rules),
[jyotisham/jyotisha](https://github.com/jyotisham/jyotisha) (which reads them) and this app's data.
The Ashtanga app (Asthika-Dharmam/ashtanga) copies this app's `data/`, so whatever gets past these
reaches it a week later.

| Script | Runs in | Catches |
| --- | --- | --- |
| `check_rules.py` | `data.yml` (before building), `adyatithi-watch.yml` | jyotisha reading few or no rules (pins on opposite sides of adyatithi's TOML → Markdown move: that pair loads **0** rules and raises nothing), a repository with no rules, a canary festival missing / moved / retimed, descriptions the exporter cannot make |
| `check_data.py` | `data.yml` (before publishing) | a build that lost festivals against the published data: total per city-year (> 3 %), per repository (> 20 %), repositories gone from `repos.json`, canaries absent from a Kali year |
| `diff_rules.py` | `adyatithi-watch.yml` (job summary) | for a person: festival by festival, what moving a pin changes (whitespace and Unicode normalization ignored) |
| `compare_data.py` | by hand, when moving a pin | for a person: two app-data builds day by day, every name and description in every script; differences in festivals named in an `--explained` list (e.g. ids a content commit touched) counted apart, so what remains is what nobody meant to change |
| `test_check_data.py` | `adyatithi-watch.yml` | the data gate itself |

`canaries.json` lists the festivals the app, the Ashtanga app (devIparva, dashamahAvidyA,
navarAtras) and the PDFs rely on. Change it only on purpose, in the commit that moves a pin.

Before moving a pin in `data-build.toml`, open the pull request and read the *adyatithi watch* run's
summary; or locally, with jyotisha's `festival/data` pointing at each adyatithi checkout:

```bash
PYTHONPATH=path/to/old/jyotisha python3 tools/adyatithi_check/check_rules.py --dump old.json
PYTHONPATH=path/to/new/jyotisha python3 tools/adyatithi_check/check_rules.py --dump new.json
python3 tools/adyatithi_check/diff_rules.py old.json new.json
```

For a bigger move (a new jyotisha, a format change), build a few city-years with each pair of pins
and compare what readers would see:

```bash
PYTHONPATH=path/to/old/jyotisha adyatithi generate app-data --years 5128 --cities Chennai,Kanchipuram --output-dir old --janma-from data
PYTHONPATH=path/to/new/jyotisha adyatithi generate app-data --years 5128 --cities Chennai,Kanchipuram --output-dir new --janma-from data
python3 tools/adyatithi_check/compare_data.py old new --ignore-url --explained explained.json
```

That is how the move to Markdown (jyotisha d3871af, adyatithi f7a8186) was checked: apart from the
festival links, the only differences were those of adyatithi's content commits since the migration.
It also found the one bug the move brought (verses of composite festivals run together), fixed in
d3871af.

jyotisha and adyatithi move together: jyotisha before 5f19bb0 reads only `*.toml`; adyatithi from
8ff2918 (its `content` branch; `master` is now a Hugo site without the rules) holds `*.md`.
