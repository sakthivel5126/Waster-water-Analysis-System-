# Dataset Documentation

## Source & Integrity
- **File:** `Data-Melbourne_F.csv` (protected original — unmodified)
- **Dimensions:** `1,382` daily records × `20` columns
- **Date Range:** `2014-01-01` through `2019-06-30` (derived from `year`, `month`, `day`)
- **SHA-256:** `F073D6A5A0C3AA9DB486BA7C5EE52ACE058A70791C97F72890C9D46C07EB7B6D`

## Columns Used in Project

| Raw Column | Clean Name | Description | Unit | Missing (Raw) | Zeros (Raw) |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `T` | `Temperature` | Mean daily temperature | °C | 0 | 5 |
| `BOD` | `BOD` | Biochemical Oxygen Demand | mg/L | 0 | 0 |
| `COD` | `COD` | Chemical Oxygen Demand | mg/L | 0 | 0 |
| `TN` | `Nitrate_TN` | Total Nitrogen | mg/L | 0 | 0 |
| `Am` | `Ammonia` | Ammonia concentration | mg/L | 0 | 0 |
| `avg_inflow` | `Inflow` | Average daily inflow | Unlabelled (dataset scale) | 0 | 0 |
| `avg_outflow` | `Outflow` | Average daily outflow | Unlabelled (dataset scale) | 0 | 0 |
| `year`, `month`, `day` | Date fields | Observation date | Calendar | 0 | 0 |

## Missing Parameters
This dataset does **not** include pH, TSS, TDS, turbidity, electrical conductivity, phosphorus, heavy metals, or microbiological/pathogen counts.

## Attribution & Licensing
- `Data-Melbourne_F.csv` originates from the existing GitHub repository (`sakthivel5126/Waster-water-Analysis-System-`).
- **License status:** No formal `LICENSE` file is present in the upstream repository. Before redistributing the code or dataset publicly under a specific open-source license, add an explicit `LICENSE` file for your code and confirm the redistribution terms of the original Melbourne wastewater dataset source.
