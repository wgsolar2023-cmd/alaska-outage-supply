# Daily shape of the hourly generation at Kotzebue in 2021 against the modelled daily shape (shape_check_kotzebue.csv).
# Stand-alone. Input: generation_breakdowns.csv of the Kotzebue Electric Association (8,760 hourly rows, local clock time, column total in kW),
# as published with the student project cited in the manuscript; not redistributed. Usage: python shape_check_kotzebue.py <generation_breakdowns.csv> <existing shape_check_kotzebue.csv>
# For December-February and June-August the mean of each clock hour is divided by the mean of all hours of the season. The model column is kept from the existing file.
import sys, pandas as pd
g = pd.read_csv(sys.argv[1]); g.index = pd.to_datetime(g.dateTime, format='%m/%d/%Y %I:%M:%S %p')
out = pd.read_csv(sys.argv[2])[['hour', 'model']]
for name, months in (('kotzebue_2021_djf', (12, 1, 2)), ('kotzebue_2021_jja', (6, 7, 8))):
    x = g.total[g.index.month.isin(months)]; out[name] = (x.groupby(x.index.hour).mean() / x.mean()).round(4).values
out.to_csv('shape_check_kotzebue.csv', index=False)
z = out.kotzebue_2021_djf; print('winter: min %.2f, max %.2f at %d:00, correlation with model %.2f' % (z.min(), z.max(), z.idxmax(), z.corr(out.model)))
