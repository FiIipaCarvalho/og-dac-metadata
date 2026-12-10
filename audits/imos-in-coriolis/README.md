# IMOS glider data in Coriolis: audit

Checked 20 to 23 November 2026. Question: are all IMOS (ANFOG) glider data available through Coriolis, so that a federated OceanGliders ERDDAP could reach them without IMOS running an ERDDAP?

## Answer

- **Mostly yes, through Copernicus Marine, not through the Coriolis glider GDAC.** Coriolis assembles the Copernicus Marine global in-situ product, and that product has every IMOS glider unit (33 per-glider files). 393 of the 444 IMOS deployments are present on at least 90% of their days. Weighted by glider-days, about 92% of IMOS deployment time is covered.
- **The values are IMOS's delayed-mode values.** In the deployment checked (Cooktown20160217, SL248), every sampled Copernicus point matched an IMOS FV01 value to rounding (pressure to 0.1 dbar, temperature to 0.001 °C), with IMOS's QC flags. The Copernicus file holds about 88% of the IMOS points.
- **But it is not a like-for-like copy**:
  - **Labelled real time:** the files are labelled data mode `R` (SG152 is `M`).
  - **Merged per glider:** all deployments of a glider sit in one file, so deployments have to be split out again.
  - **Fewer variables:** irradiance, backscatter (except SG152), depth-averaged currents and sensor metadata are dropped.
  - **Not current:** IMOS missions since April 2026 are missing.
- **Not on any ERDDAP.** Neither the Coriolis glider GDAC ERDDAP nor EMODnet Physics serves these files.
- **The Coriolis glider GDAC (EGO files) holds no IMOS data.** CORA (the Coriolis delayed-mode re-analysis) holds IMOS glider data for three gliders in August to October 2011 only.

## What is where, and how to reach it

| Route | What it holds for IMOS gliders | Format | How to reach it |
|---|---|---|---|
| Coriolis EGO glider GDAC | Nothing (0 of 1,121 deployments in its ERDDAP; no IMOS rows in `glider_traj_index.txt`) | EGO, one file per deployment | `https://data-oceangliders.ifremer.fr/`, ERDDAP dataset `OceanGlidersGDACTrajectories` at `https://erddap.ifremer.fr/erddap/` |
| Copernicus Marine global in-situ NRT (`INSITU_GLO_PHYBGCWAV_DISCRETE_MYNRT_013_030`), history folder | All 33 IMOS units, 2008 to 2026, institution "Australian Ocean Data Network" | Copernicus in-situ NetCDF, one file per glider (`GL_PR_GL_<unit>.nc`), profiles on depth levels, `R` data mode | S3: `https://s3.waw3-1.cloudferro.com/mdl-native-01/native/INSITU_GLO_PHYBGCWAV_DISCRETE_MYNRT_013_030/cmems_obs-ins_glo_phybgcwav_mynrt_na_irr_202311/history/GL/`; index `index_history.txt` in the dataset folder; also through the Copernicus Marine Toolbox |
| Same product, monthly folder | Recent months for active units (e.g. SL1212 to 2026-08, SL209 to 2024-09) | Same, one file per glider and month | `.../monthly/GL/`, index `index_monthly.txt` |
| Same product, latest (last 30 days) | No IMOS gliders on 2026-11-19 | Same, daily files | `.../latest/`, index `index_latest.txt` |
| CORA re-analysis (`INSITU_GLO_PHY_TS_DISCRETE_MY_013_001`, release 202611) | 1,316 IMOS profiles, Aug to Oct 2011 only, three platforms (58951, 58952, 58953), data mode `R`, 2 m bins | One file per day and platform type (`CO_DMQCGL01_<date>_PR_GL.nc`) | `https://s3.waw3-1.cloudferro.com/mdl-native-03/native/INSITU_GLO_PHY_TS_DISCRETE_MY_013_001/cmems_obs-ins_glo_phy-temp-sal_my_cora_irr_202611/global/<year>/` |
| Coriolis data selection portal | The CORA/Coriolis database records above (e.g. platform 58951, station 24188871, 17 Sep 2011, labelled SG997) | Web portal | `https://www.coriolis.eu.org` data selection |
| IMOS itself (for comparison) | 444 files: 436 delayed mode (FV01) and 8 real time (FV00) | IMOS NetCDF, one file per deployment | S3: `https://imos-data.s3-ap-southeast-2.amazonaws.com/IMOS/ANFOG/` (publicly listable) |

Identifiers:
- **Copernicus files:** each file gives the IMOS unit (`platform_code`), a Coriolis code (`coriolis_platform_code`, e.g. EXGL0033) and, for most units since 2011, a WMO number (`wmo_platform_code`); see `cmems_platforms.csv`.
- **Unit names:** IMOS unit RU29 is named SLU29 in Copernicus.
- **CORA:** CORA uses older GTS-style numbers (589xx) for the 2011 profiles.

## Coverage of IMOS deployments in Copernicus

A deployment counts as covered on a day if any Copernicus profile falls within its time window, matched by unit name, or by time (3 h) and position (10 km) against the IMOS track, whichever is higher.

| | Deployments |
|---|---|
| Present (90% of days or more) | 393 |
| Partial (50 to 90%) | 11 |
| Partial (under 50%) | 5 |
| Absent | 35 |
| Total | 444 |

Absent deployments, by glider:
- **SL281:** 17 deployments, 2012 to 2019 (Kimberley, Pilbara, Perth Canyon, Bremer, Two Rocks, Spencer Gulf, Yamba, Cairns, Cooktown, Tasmania East Coast, PNG, Portland). The SL281 file in Copernicus covers only 2013-12 to 2020-12, and no profiles fall in these deployments.
- **SL239:** 4 deployments, 2017 to 2018 (Portland and Two Rocks).
- **SL210:** 3 deployments, Storm Bay 2011.
- **SL502:** Mission Beach 2021-11.
- **2026 missions:** Bass Strait (April) and Mission Beach (May), both archived, plus all 8 IMOS real-time missions from September to November 2026.

Partial deployments (e.g. Storm Bay 2013-05 at 41%, Yamba 2016-08 at 22%) are listed with their day coverage in `imos_in_coriolis_by_deployment.csv`.

## Other findings

- **Portal example:** platform 58951 at 29.8°S, 114.0°E on 17 Sep 2011 is the Perth seaglider deployment `Perth20110626_1` (IMOS unit SG514); the portal's "SG997" label doesn't match an IMOS unit name.
- **CORA has a 2011 Coral Sea glider that IMOS doesn't:** platform 58952 (243 profiles, 15°S, 146°E, 15 Aug to 5 Oct 2011) matches no IMOS deployment and isn't in Copernicus. [verify with IMOS]
- **CORA's SOTS 2011 data run longer than IMOS's file:** platform 58953 (Southern Ocean Time Series) runs to 27 Sep 2011, while the IMOS file SOTS20110806 ends on 31 Aug. [verify]
- **Copernicus appears to take IMOS's archive files rather than its real-time feed:** the latest folder has no IMOS gliders, live 2026 missions are missing, and the values match FV01. [inference]

## What this means for a federated OceanGliders ERDDAP

- **Copernicus/Coriolis isn't a substitute for IMOS's own files:**
  - **Gaps:** about 8% of IMOS deployment time is missing, including 2026.
  - **Data mode mislabelled:** delayed-mode data are labelled real time.
  - **Variables dropped.**
  - **Deployments merged:** each file holds all of a glider's deployments.
  - **No ERDDAP:** an OceanGliders ERDDAP would still have to hold copies.
- **The simpler route is IMOS's public S3 archive:** one file per deployment, delayed-mode QC, all variables. An ERDDAP run by OceanGliders or a partner can serve files from a remote URL, so IMOS would not need to run an ERDDAP. What's needed from IMOS: agreement and attribution, a stable file layout, and a variable mapping to OG1. [verify ERDDAP's remote S3 caching on this bucket with the data management team]

## Rerun

```
python3.11 -P fetch_inputs.py WORK          # IMOS S3 listing, Copernicus index and AODN glider files (about 4.4 GB)
python3.11 -P fetch_cora_imos.py WORK       # CORA daily glider files for days with an IMOS glider at sea; keeps AU profiles only
python3.11 -P audit_imos_in_coriolis.py WORK
python3.11 -P cmems_posmatch.py WORK
```

Position matching uses the hourly IMOS tracks in `store/tracks/source=IMOS/` (from `harvest/fetch_tracks.py`).

## Files

- `imos_in_coriolis_by_deployment.csv`: one row per IMOS file. Columns:
  - `cmems_profiles`, `cmems_day_cover`: Copernicus coverage by unit name.
  - `cmems_pos_profiles`, `cmems_pos_day_cover`, `cmems_pos_units`: coverage by position.
  - `cmems_cover`, `class`: the combined figure and its class.
  - `cora_profiles`, `cora_day_cover`, `cora_platforms`: CORA coverage.
- `cmems_platforms.csv`: the 33 Copernicus IMOS files: unit, Coriolis code, WMO, data mode, profiles, mean levels per profile, time span, variables.
- `cora_imos_profiles.csv`: every Australian profile found in CORA (platform, station reference, time, position, matched IMOS deployment).
- `cora_day_status.csv`: the CORA days checked (`ok`; `missing_file` means CORA has no glider file that day).
