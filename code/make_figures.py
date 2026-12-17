# Draws Figures 1-7 and S1 of the manuscript. Run last, in the same session as the other scripts (README, step 4):
# it uses the result tables in the working folder and, for Figures 6 and 7, the objects that run_v08_meter.py and
# run_v12_measured.py leave in the session. Figure S1 reads noatak_event_traces.csv. Plain matplotlib, 400 dpi PNG.
import numpy as np, pandas as pd, matplotlib  # FIG_DPI sets the resolution (default 400; 1100 gives at least 3,543 px for a single-column figure)
matplotlib.use('Agg'); import matplotlib.pyplot as plt

def style(base=9, sec=8, tick=7):
    plt.rcParams.update({'font.family': 'sans-serif', 'font.size': base, 'axes.labelsize': base, 'axes.titlesize': base,
        'legend.fontsize': sec, 'xtick.labelsize': tick, 'ytick.labelsize': tick, 'axes.linewidth': .6,
        'xtick.direction': 'out', 'ytick.direction': 'out', 'xtick.major.size': 3, 'ytick.major.size': 3,
        'xtick.major.width': .6, 'ytick.major.width': .6, 'axes.spines.top': False, 'axes.spines.right': False,
        'axes.grid': False, 'legend.frameon': False, 'savefig.dpi': int(__import__('os').environ.get('FIG_DPI','400')), 'savefig.bbox': 'tight',
        'axes.titleweight': 'normal', 'axes.titlelocation': 'left', 'lines.linewidth': 1.5, 'patch.linewidth': .6,
        'pdf.fonttype': 42, 'ps.fonttype': 42})

def letter(ax, s, dx=-.18, dy=1.02):
    ax.text(dx, dy, s, transform=ax.transAxes, fontweight='bold', fontsize=plt.rcParams['font.size'] + 1, va='bottom', ha='left')

def strip_median(ax, groups, values, colors, jitter=.12):
    for i, (ys, c) in enumerate(zip(values, colors)):
        ys = np.asarray(ys, float); ys = ys[~np.isnan(ys)]
        jit = (np.random.default_rng(i).random(ys.size) - .5) * 2 * jitter
        ax.scatter(np.full(ys.size, i) + jit, ys, s=10, color=c, alpha=.6, linewidths=0, zorder=2)
        m = np.median(ys); ax.plot([i - .22, i + .22], [m, m], color='black', lw=1.6, zorder=3)
    ax.set_xticks(range(len(groups))); ax.set_xticklabels(groups)

style()
RES = pd.read_csv('reserve_islanding.csv'); SP = pd.read_csv('split_policy.csv'); HOD = pd.read_csv('start_hour.csv')
NE = pd.read_csv('battery_needed_95pct.csv'); LOOK = pd.read_csv('lookahead_rule.csv'); PAIR = pd.read_csv('lookahead_paired.csv', index_col=0)
TAB = pd.read_csv('lookahead_tables.csv')
COL = {'2x/2h': '#4C72B0', '3x/4h': '#C44E52'}; MK = {'2x/2h': 'o', '3x/4h': 's'}

# Figure 1. Fuel saving against coverage for all-year floors of 0-100%; medians across 59 plants, critical load 25%.
q = RES[RES.share == .25].groupby(['opt', 'policy', 'floor', 'season'])[['save', 'cov24_charge', 'cov4_bat']].median()
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9))
for o in COL:
    a = q.loc[(o, 'all')]; s = a.xs('summer', level='season'); w = a.xs('winter', level='season')
    axs[0].plot(s.save, s.cov24_charge, '-', marker=MK[o], color=COL[o], label=o.replace('x', ' x PV, ').replace('/', '').replace('h', ' h battery'))
    axs[1].plot(w.save, w.cov4_bat, '-', marker=MK[o], color=COL[o])
    if o == '3x/4h':
        for f_ in (0, .4, 1.):
            r = s.loc[f_]; axs[0].annotate(f'floor {int(f_*100)}%', (r.save, r.cov24_charge), xytext=(-14, -15) if f_ < 1 else (-20, 7), textcoords='offset points', fontsize=7, color='#444')
    ww = q.loc[(o, 'winter', .9, 'winter')]; axs[1].plot(ww.save, ww.cov4_bat, MK[o], mfc='white', color=COL[o], ms=7)
    sp = SP[(SP.share == .25) & (SP.opt == o) & (SP.floor == .4) & (SP.season == 'summer')][['save', 'cov24_charge']].median()
    axs[0].plot(sp.save, sp.cov24_charge, MK[o], mfc='white', color=COL[o], ms=7)
axs[0].set_xlabel('Fuel saving (%)'); axs[0].set_ylabel('Summer starts lasting 24 h (%)')
axs[1].set_xlabel('Fuel saving (%)'); axs[1].set_ylabel('Winter starts lasting 4 h (%)')
axs[0].set_title('Summer: a 40% floor doubles 24 h supply'); axs[1].set_title('Winter: a 90% floor costs little')
axs[0].legend(loc='upper left', bbox_to_anchor=(0, .85), fontsize=7)
axs[1].annotate('90% in Nov-Mar only', (q.loc[('3x/4h', 'winter', .9, 'winter')].save, 100), xytext=(-95, -40), textcoords='offset points', fontsize=7, arrowprops=dict(arrowstyle='-', lw=.6, color='#666'))
for a, l in zip(axs, 'ab'): a.margins(.08); letter(a, l)
fig.tight_layout(); fig.savefig('fig1_reserve_tradeoff.png'); plt.close(fig)

# Figure 2. Share of starts lasting 24 h by local hour of the start, 3x/4h, floors 0, 60, 100%.
hh = HOD[HOD.opt == '3x/4h'].groupby(['floor', 'season', 'hour']).cov24_charge.median()
grey = {0.: '#999999', .6: '#C44E52', 1.: '#5A1E20'}; ls = {0.: '--', .6: '-', 1.: ':'}
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.6), sharey=True)
for a, sn in zip(axs, ('summer', 'winter')):
    for f_ in (0., .6, 1.):
        y = hh.loc[(f_, sn)]; a.plot(y.index, y.values, ls[f_], color=grey[f_], lw=1.6, label=f'floor {int(f_*100)}%')
    a.set_xticks([0, 6, 12, 18, 23]); a.set_xlabel('Hour diesel stops (local)')
axs[0].set_ylabel('Starts lasting 24 h (%)'); axs[0].set_title('June-August'); axs[1].set_title('December-February')
axs[1].legend(loc='center right', fontsize=7)
for a, l in zip(axs, 'ab'): a.margins(.04); letter(a, l)
fig.tight_layout(); fig.savefig('fig2_start_hour.png'); plt.close(fig)

# Figure 3. Battery needed for 95% of winter starts, by duration and critical share.
fig, ax = plt.subplots(figsize=(3.5, 2.7))
m = NE[(NE.season == 'winter') & (NE['mode'] == 'charge')].groupby('share')[['E4', 'E8', 'E24', 'E72']].median()
for sh, mk, cc in ((.1, 'o', '#9BB3D6'), (.25, 's', '#4C72B0'), (.5, '^', '#1F3A63')):
    ax.plot([4, 8, 24, 72], m.loc[sh].values, '-', marker=mk, color=cc, label=f'{int(sh*100)}% of load')
ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xticks([4, 8, 24, 72]); ax.set_xticklabels(['4', '8', '24', '72'])
ax.set_yticks([1, 2, 4, 8, 16, 48]); ax.set_yticklabels(['1', '2', '4', '8', '16', '48']); ax.minorticks_off()
ax.set_xlabel('Hours of supply in winter'); ax.set_ylabel('Battery needed (h of mean load)')
ax.set_title('Winter supply is set by battery size'); ax.legend(loc='upper left', fontsize=7); ax.margins(.08)
fig.tight_layout(); fig.savefig('fig3_winter_battery.png'); plt.close(fig)

# Figure 4. Median reserve floor of the 95% table by month and hour, 3x/4h.
t = TAB[(TAB.opt == '3x/4h') & (TAB.q == .95)].copy()
t['fl'] = np.where(t.month.isin([11, 12, 1, 2, 3]), t.floor_8h, t.floor_24h); G = 100 * t.groupby(['month', 'hour']).fl.median().unstack()
fig, ax = plt.subplots(figsize=(3.5, 2.9)); im = ax.imshow(G.values, aspect='auto', cmap='viridis', vmin=0, vmax=100, origin='upper', extent=(-.5, 23.5, 12.5, .5))
ax.set_yticks(range(1, 13)); ax.set_yticklabels(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']); ax.set_xticks([0, 6, 12, 18, 23]); ax.set_xlabel('Local hour')
for sd in ('top', 'right'): ax.spines[sd].set_visible(True)
ax.set_title('Reserve floor by month and hour'); cb = fig.colorbar(im, ax=ax, pad=.03); cb.set_label('Floor (% of battery capacity)'); cb.set_ticks([0, 25, 50, 75, 100])
fig.savefig('fig4_table.png'); plt.close(fig)

# Figure 5. Month-by-hour reserve tables against fixed floors (2014-2023), and per-plant gain at equal coverage.
L3 = LOOK[LOOK.opt == '3x/4h']; md = L3.groupby('policy')[['save', 'target']].median()
FIXL = ['none', 'winter90', 'split20', 'split40', 'split60', 'split80', 'split100']; TABL = ['table_q50', 'table_q80', 'table_q95', 'table_q100']
GREY, FOC, ORC = '#6B6B6B', '#0B6E99', '#B5541C'
fig, (a, bx) = plt.subplots(1, 2, figsize=(7.2, 3.1), gridspec_kw=dict(width_ratios=[1.45, 1], wspace=.42))
a.plot(md.target[FIXL], md.save[FIXL], '-o', color=GREY, ms=4, lw=1, zorder=2)
a.plot(md.target[TABL], md.save[TABL], '-s', color=FOC, ms=5, lw=1.6, zorder=3)
a.plot(md.target['oracle'], md.save['oracle'], marker='D', color=ORC, ms=6, ls='none', zorder=4)
lab = {'none': ('no reserve', (5, 4)), 'winter90': ('90% Nov–Mar', (4, 8)), 'split40': ('+40% Apr–Oct', (-78, -16)), 'split100': ('+100% Apr–Oct', (-70, -3))}
for k, (tx, o) in lab.items(): a.annotate(tx, (md.target[k], md.save[k]), xytext=o, textcoords='offset points', fontsize=7, color=GREY, arrowprops=dict(arrowstyle='-', color=GREY, lw=.5, shrinkA=1, shrinkB=3) if k == 'split40' else None)
for k, tx, o in zip(TABL, ('q50', 'q80', 'q95', 'q100'), ((-8, -12), (5, 4), (5, 4), (5, 4))): a.annotate(tx, (md.target[k], md.save[k]), xytext=o, textcoords='offset points', fontsize=7, color=FOC)
a.annotate('perfect foresight', (md.target['oracle'], md.save['oracle']), xytext=(-38, 9), textcoords='offset points', fontsize=8, color=ORC)
a.text(40, 23.6, 'fixed floor', color=GREY, fontsize=8); a.text(26, 25.9, 'month-by-hour\nreserve table', color=FOC, fontsize=8, va='bottom')
a.set_xlabel('Starts meeting the target, 2014–2023 (%)'); a.set_ylabel('Fuel saving (%)'); a.set_xlim(20, 102); a.set_ylim(22, 29); a.set_title('Month-by-hour table keeps more fuel saving'); letter(a, 'a')
V5 = [PAIR[k].dropna().values for k in ('table_q95_gain', 'table_q100_gain', 'oracle_gain')]   # plants whose coverage lies within the range of the fixed settings
strip_median(bx, [f'table\nq95\n({len(V5[0])})', f'table\nq100\n({len(V5[1])})', f'perfect\nforesight\n({len(V5[2])})'], V5, [FOC, FOC, ORC])
bx.axhline(0, color=GREY, lw=.6); bx.set_ylabel('Fuel saving kept vs fixed floor\nat equal coverage (points)'); bx.set_title('Plants in range (n)'); bx.margins(x=.15); letter(bx, 'b', dx=-.3)
fig.savefig('fig5_lookahead.png'); plt.close(fig)

# Figure 6. Metered water plants (needs run_v08_meter.py in this session: prof, village, duration, series, VIL).
P24 = pd.read_csv('daily_profile.csv').relative_load.values; P24 = P24 / P24.mean()
ST = [('Kwethluk_WTP', 'Kwethluk'), ('Eek_both_meters', 'Eek (two meters)'), ('Kotlik_WTP', 'Kotlik'), ('Buckland_WTP', 'Buckland')]; C6 = ['#0B6E99', '#B5541C', '#3F7F4C', '#7A5195']; M6 = ['o', 's', '^', 'D']
fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw=dict(wspace=.38))
a.plot(range(24), P24, color='#6B6B6B', lw=1.2, ls='--', zorder=1); a.text(.3, .73, 'village load model', color='#6B6B6B', fontsize=8)
for (st, nm), c, mk in zip(ST, C6, M6): a.plot(range(24), prof[(st, 2024)], color=c, marker=mk, ms=3, lw=1.2, label=nm)
a.set_xlabel('Local hour'); a.set_ylabel('Power relative to winter mean'); a.set_xticks([0, 6, 12, 18, 23]); a.set_ylim(.6, 1.62); a.set_yticks([.6, .8, 1, 1.2, 1.4]); a.legend(loc='upper left', ncol=2); a.set_title('Water-plant load is nearly flat'); letter(a, 'a')
for hh_, off, al in ((2, .18, .55), (4, -.18, 1.)):
    for i, ((st, nm), c) in enumerate(zip(ST, C6)):
        vi = village(VIL.get(st, 'Eek'), 2024)
        d = duration(series('Eek_WTP', 2024) + series('Eek_circulation', 2024) if st == 'Eek_both_meters' else series(st, 2024), .9 * hh_ * vi['fy_mean_kW'])
        med, lo, hi = np.nanmedian(d), np.nanmin(d), np.nanmax(d); b.barh(i + off, med, height=.3, color=c, alpha=al, edgecolor=c)
        if med < 72: b.plot([lo, hi], [i + off] * 2, color='k', lw=.8); b.text(hi + 1.5, i + off, f'{med:.0f} h', va='center', fontsize=7)
        else: b.text(73.5, i + off, '≥72 h', va='center', fontsize=7)
b.set_yticks(range(len(ST))); b.set_yticklabels([n for _, n in ST]); b.invert_yaxis(); b.set_xlim(0, 86); b.set_xticks([0, 24, 48, 72]); b.set_xlabel('Hours carried by the battery alone'); b.set_title('From a 90% reserve: 4 h (dark), 2 h (light)'); letter(b, 'b', dx=-.32)
fig.savefig('fig6_meter.png'); plt.close(fig)

# Figure S1. Noatak event, 26-27 December 2023, traces read from the published plant-monitor chart.
NT = pd.read_csv('noatak_event_traces.csv'); h, inv, soc, ld = NT.hours_akst.values, NT.inverter_kW.values, NT.soc_pct.values, NT.load_kW.values
fig, (a, b) = plt.subplots(2, 1, figsize=(3.5, 3.6), sharex=True, gridspec_kw=dict(hspace=.12))
a.plot(h, ld, color='#B5541C', lw=.7, label='village load'); a.plot(h, inv, color='#0B6E99', lw=1.2, label='battery inverter')
a.set_ylabel('Power (kW)'); a.set_ylim(-40, 560); a.legend(loc='upper right', ncol=2); a.set_title('Battery inverter discharge, about 1 h'); letter(a, 'a', dx=-.22)
b.plot(h, soc, color='#3F7F4C', lw=1.2); b.set_ylabel('State of charge (%)'); b.set_ylim(0, 100); b.set_xlabel('Hours from 00:00 on 26 December 2023'); b.set_xticks([0, 12, 24, 36, 48]); b.set_xlim(0, 48)
b.annotate('recharge at about 14 kW, 25 h', (30, 45), xytext=(17, 82), fontsize=7, color='#3F7F4C'); letter(b, 'b', dx=-.22)
fig.savefig('figS1_noatak_event.png'); plt.close(fig)

# Figure 7. Metered whole-village load (needs run_v12_measured.py in this session: D; reads measured_load_test.csv).
style(9, 8, 7); R8 = pd.read_csv('measured_load_test.csv')
fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.5), gridspec_kw=dict(width_ratios=[1, 1, 1.05], wspace=.42)); CM, CA = '#1f4e79', '#b5651d'
for a, (k, d), let in zip(ax[:2], D.items(), 'ab'):
    j = np.isin(d['mth'], [12, 1, 2])
    for L, cn, lb, lst in ((d['Lm'], CM, 'measured', '-'), (d['La'], CA, 'model', '--')):
        p = pd.Series(L[j]).groupby(d['hr'][j]).mean(); p = p / p.mean(); a.plot(p.index, p.values, lst, color=cn, lw=1.6, label=lb)
    a.set_title(k); a.set_xlabel('Local hour'); a.set_xticks([0, 6, 12, 18, 23]); a.set_ylim(.70, 1.27); a.margins(x=.03); letter(a, let)
ax[0].set_ylabel('Dec–Feb load / daily mean'); ax[0].legend(loc='lower right'); ax[1].set_yticklabels([])
cols = ['djf4_bat', 'djf8', 'djf24', 'jja24', 'jja72']; lab8 = {'djf4_bat': 'winter 4 h', 'djf8': 'winter 8 h', 'djf24': 'winter 24 h', 'jja24': 'summer 24 h', 'jja72': 'summer 72 h'}
mk8 = {'djf4_bat': 'o', 'djf8': 's', 'djf24': '^', 'jja24': 'D', 'jja72': 'v'}; cc8 = {'djf4_bat': '#1f4e79', 'djf8': '#4f81bd', 'djf24': '#8fb4d9', 'jja24': '#b5651d', 'jja72': '#d9a066'}
Rm = R8[R8.load == 'measured'].reset_index(drop=True); Ra = R8[R8.load == 'model'].reset_index(drop=True)
a = ax[2]; a.plot([0, 100], [0, 100], color='#6B6B6B', lw=.8, zorder=0)
for c_ in cols: a.scatter(Rm[c_], Ra[c_], s=14, marker=mk8[c_], facecolor='none', edgecolor=cc8[c_], lw=.9, label=lab8[c_])
a.set_xlabel('Coverage, measured load (%)'); a.set_ylabel('Coverage, model load (%)'); a.set_xlim(-4, 104); a.set_ylim(-4, 104); a.set_aspect('equal'); a.set_title('Both villages'); letter(a, 'c', dx=-.42)
a.legend(loc='upper left', bbox_to_anchor=(1.0, 1.0), handletextpad=.2)
fig.savefig('fig7_measured_load.png'); plt.close(fig)
print('Figures 1-7 and S1 written')
