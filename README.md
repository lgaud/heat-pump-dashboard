# Heat Pump Energy Usage Scenarios in Ontario, Canada

## [☁ View On Plotly Cloud](https://css-ontario-heating.plotly.app//)

Created as a course project for [Climate Solutions and Strategies](https://skillup.earth/curriculum) (final submission due December 22, 2026).

## Description
This dashboard focuses on heating systems in Ontario on relatively cold days to look at impacts on peak demand of widespread electrification of heating systems. 

At present, the most common type of system in single family homes is a natural gas powered forced air furnace. In rural areas without natural gas pipelines, this may be oil, propane, and sometimes wood instead; the electricity requirements for fans are similar. This is very commonly paired with an air conditioner for summer cooling. "Standard" heat pumps can provide heating in shoulder seasons, but cannot operate on the coldest days anywhere in the province; while these reduce overall CO2 emissions, the system in operation on a cold day would typically be a backup fossil fuel powered furnace. Cold Climate Air Source Heat Pumps are now able to operate down to about -30C (depending on model) though heat output is reduced at lower temperatures, and so they are typically installed with some sort of backup system which may be a fossil fuel based furnace or electric strips built into the air exchanger unit.

At present, Ontario electricity usage peaks in the summer with cooling demand. In the near term, increasing electrification of heating will make the winter peaks closer to the summer peak, while at some point annual peak demand will shift to a cold winter morning. Converting a home from electric heat to a cold climate air source heat pump will have a large reduction in total annual energy usage, but potentially only a small reduction at peak. Ground source heat pumps have substantially lower impact on peak loads however they are expensive to install and not suitable for all homes.

### Relative to Design Temperature
This models overall electrical usage relative to the local design temperature for the regions of the province - a simplified assumption that it is a fixed number of degrees below design temperature everywhere in the province.

## Historic Demand
This tab provides some context for total demand in Ontario, in 2025 and during January 2026. January 2026 had some very cold days, particularly the 23rd-25th.

## Assumptions & Data Sources
- Many values are from the spreadsheet accompanying [An Analysis of the Potential for Air Source Heat Pumps to Reduce the Energy Costs and Greenhouse Gas Pollution of Ontario’s Electrically-Heated Homes][1]
    - Heating loads are based on a home needing 36000 BTU at -20 - this is represents a typical *detached* home
- Heating System defaults are from [CER's 2026 Market Snapshot: Canada’s heat pump market has grown nearly sixfold since 2000][2]
    - I have been unable to find a figure for Ground Source Heat Pumps. I have assumed that the relatively stable number of heat pumps prior to 2020 are Ground Source heat pumps (approximately 50,000 in Ontario), and the growth since then is Cold Climate Air Source Heat Pumps. I found another [CER article][3] which states that in 2015 there were 339 995 heat pumps in Ontario, "the vast majority of which" are air source. These numbers are consistent from the newer source counting "primary" heating systems, where non-cold climate air source heat pumps aren't a primary system. 
    - This represents all homes, not just detached homes. At present the estimated electrical usage is thus high, as electric heating systems are more common in multi-unit buildings which typically have a lower heating load than a detached home.
    - As of December 15th, 2026, the source database at NRCAN (e.g. Table 27) has been unavailable due to a technical issue for several days.
- [Weather Data is from Environment Canada][4]
- [Electrical Demand data is from IESO][5]

## Running
This project uses Python and was set up using uv

### Dashboard
`uv run python app.py`

[1]: https://www.cleanairalliance.org/an-analysis-of-the-potential-for-air-source-heat-pumps-to-reduce-energy-costs-and-greenhouse-gas-pollution/
[2]: https://www.cer-rec.gc.ca/en/data-analysis/energy-markets/market-snapshots/2026/market-snapshot-canadas-heat-pump-market-has-grown-nearly-sixfold-since-2000.html
[3]: https://www.cer-rec.gc.ca/en/data-analysis/energy-markets/market-snapshots/2018/market-snapshot-steady-growth-heat-pump-technology.html
[4]: https://climate.weather.gc.ca/historical_data/search_historic_data_e.html
[5]: https://reports-public.ieso.ca/public/Demand