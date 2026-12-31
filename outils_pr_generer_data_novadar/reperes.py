"""Calcul de référence des repères de validation à partir des fichiers bruts (nettoyage minimal attendu des étudiants)."""
import glob, json, os, re, sys
import pandas as pd, numpy as np

S = sys.argv[1] if len(sys.argv) > 1 else 'novadar_donnees'
pd.set_option('display.width', 200)


def lire_csv(f):
    if os.path.getsize(f) == 0: return pd.DataFrame()
    t = open(f, encoding='utf-8').readline()
    df = pd.read_csv(f, sep=';' if ';' in t else ',', dtype=str, keep_default_na=False)
    df['_fichier'] = os.path.basename(f); return df


def tous(flux, ext='csv'):
    fs = sorted(f for f in glob.glob(f'{S}/{flux}/{flux}_*.{ext}') if '(1)' not in f)
    if ext == 'csv': return pd.concat([lire_csv(f) for f in fs], ignore_index=True)
    return pd.concat([pd.read_json(f, lines=True, dtype=False) for f in fs if os.path.getsize(f)], ignore_index=True)


num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', '.'), errors='coerce')
mp = pd.read_csv(f'{S}/referentiels/correspondance_codes_articles.csv').set_index('ancien_code').sku.to_dict()
prod = pd.read_csv(f'{S}/referentiels/produits.csv')
pc = prod.drop_duplicates('sku', keep='first')[['sku', 'categorie', 'sous_categorie', 'marque']]

v = tous('ventes'); v['sku'] = v.sku.map(lambda x: mp.get(x, x))
v['quantite'] = num(v.quantite); v['prix'] = num(v.prix_unitaire); v['remise'] = num(v.remise_pct)
v['date'] = pd.to_datetime(v.date_commande); v['an'] = v.date.dt.year
v['ca'] = v.quantite * v.prix * (1 - v.remise / 100)
print('doublons de lignes ventes :', v.duplicated(['id_commande', 'num_ligne']).sum())
v = v.merge(pc, on='sku', how='left')

r = tous('retours'); r['sku'] = r.sku.map(lambda x: mp.get(x, x)); r['quantite'] = num(r.quantite)
MOT = {'DEF': 'DEF', 'DEFECT': 'DEF', 'Défectueux': 'DEF', '01': 'DEF', 'NCD': 'NCD', 'Non conforme': 'NCD', '02': 'NCD', 'ABI': 'ABI',
       'Colis endommagé': 'ABI', '03': 'ABI', 'RET': 'RET', 'Rétractation': 'RET', '04': 'RET', 'ERR': 'ERR', 'Erreur commande': 'ERR', '05': 'ERR'}
r['motif'] = r.motif.map(MOT); r['num_ligne'] = r.num_ligne.astype(str)
rl = r.groupby(['id_commande', 'num_ligne']).agg(qr=('quantite', 'sum'), qdef=('quantite', lambda s: s[r.loc[s.index, 'motif'] == 'DEF'].sum())).reset_index()
v = v.merge(rl, on=['id_commande', 'num_ligne'], how='left').fillna({'qr': 0, 'qdef': 0})

print('\n== Taux de retour (unités retournées des ventes de la période ÷ unités vendues), par année de vente')
g = v.groupby('an').agg(unites=('quantite', 'sum'), ret=('qr', 'sum'), dfx=('qdef', 'sum'), ca=('ca', 'sum'), cmd=('id_commande', 'nunique'))
g['taux_retour'] = (100 * g.ret / g.unites).round(1); g['taux_defaut'] = (100 * g.dfx / g.unites).round(1); print(g)
print('\n== par catégorie (2024, 2025)')
h = v[v.an.isin([2024, 2025])].groupby(['categorie', 'an']).apply(lambda d: round(100 * d.qr.sum() / d.quantite.sum(), 1)).unstack(); print(h)
print('\n== Vitalis par produit et par semestre')
vv = v[v.sku.isin(['PEM-BLD-600', 'PEM-BLD-800', 'PEM-HAC-300'])].copy(); vv['periode'] = np.where(vv.date < '2025-03-01', 'avant 03/2025', 'depuis 03/2025')
print(vv[vv.an >= 2024].groupby(['sku', 'periode']).apply(lambda d: pd.Series(dict(u=d.quantite.sum(), r=d.qr.sum(), de=d.qdef.sum(), t=round(100 * d.qr.sum() / d.quantite.sum(), 1), td=round(100 * d.qdef.sum() / d.quantite.sum(), 1)))))
x = v[(v.an == 2025)]
pem = x[x.categorie == 'Petit électroménager']; hors = pem[~pem.sku.isin(['PEM-BLD-600', 'PEM-BLD-800', 'PEM-HAC-300'])]
print('PEM 2025 hors Vitalis :', round(100 * hors.qr.sum() / hors.quantite.sum(), 1))
print('2025 hors Vitalis toutes catégories :', round(100 * x[~x.sku.isin(['PEM-BLD-600', 'PEM-BLD-800', 'PEM-HAC-300'])].qr.sum() / x[~x.sku.isin(['PEM-BLD-600', 'PEM-BLD-800', 'PEM-HAC-300'])].quantite.sum(), 1))
print('\n== motifs 2024 vs 2025 (unités)')
rr = r.merge(v[['id_commande', 'num_ligne', 'an']].drop_duplicates(), on=['id_commande', 'num_ligne'])
print(rr[rr.an.isin([2024, 2025])].pivot_table(index='motif', columns='an', values='quantite', aggfunc='sum'))

# ---- livraisons
l = tous('livraisons', 'jsonl'); l = l.drop_duplicates(['id_commande', 'evenement', 'horodatage'])
l['ts'] = pd.to_datetime(l.horodatage.str[:19])
liv = l[l.evenement == 'livre'].copy(); liv['date_l'] = liv.ts.dt.normalize(); liv['promise'] = pd.to_datetime(liv.date_promise)
liv['a_temps'] = (liv.date_l <= liv.promise).astype(int)
cmd = v.drop_duplicates('id_commande')[['id_commande', 'an', 'ville_livraison', 'date']]
vil = pd.read_csv(f'{S}/referentiels/villes.csv').set_index('ville').region
liv = liv.merge(cmd, on='id_commande'); liv['region'] = liv.ville_livraison.map(vil)
liv['endom'] = (liv.etat_colis == 'endommage').astype(int)
print('\n== Livraison à temps (OTD) par année')
print(liv.groupby('an').a_temps.mean().mul(100).round(1))
print(liv[liv.an.isin([2024, 2025])].pivot_table(index='region', columns='an', values='a_temps', aggfunc='mean').mul(100).round(1))
s2 = liv[(liv.date >= '2025-07-01') & (liv.date < '2026-01-01')]
print('S2 2025 par transporteur :\n', s2.groupby('transporteur').agg(n=('a_temps', 'size'), otd=('a_temps', 'mean'), endom=('endom', 'mean')).round(3))
print('Sud S2 2024 / S2 2025 :', round(100 * liv[(liv.region == 'Sud') & (liv.date >= '2024-07-01') & (liv.date < '2025-01-01')].a_temps.mean(), 1),
      round(100 * s2[s2.region == 'Sud'].a_temps.mean(), 1))

# ---- avis
a = tous('avis', 'jsonl'); print('\navis :', len(a), 'dont doublons texte+commande+sku :', a.duplicated(['id_commande', 'sku', 'texte']).sum(), 'vides :', (a.texte == '').sum())
a = a.drop_duplicates(['id_commande', 'sku', 'texte']); a['n5'] = num(a.note) * 5 / num(a.echelle)
a['an'] = pd.to_datetime(a.date_avis).dt.year
print(a.groupby('an').n5.agg(['size', 'mean']).round(2))
a2 = a.merge(pc, on='sku'); print(a2[a2.an.isin([2024, 2025])].pivot_table(index='categorie', columns='an', values='n5', aggfunc='mean').round(2))
print('Blender 600 2025 :', round(a2[(a2.sku == 'PEM-BLD-600') & (a2.an == 2025)].n5.mean(), 2), '2024 :', round(a2[(a2.sku == 'PEM-BLD-600') & (a2.an == 2024)].n5.mean(), 2))

# ---- NPS
n = tous('nps'); n['score'] = num(n.score); n['an'] = pd.to_datetime(n.date_reponse).dt.year
nps = lambda s: round(100 * ((s >= 9).mean() - (s <= 6).mean()), 1)
print('\n== NPS', n.groupby('an').score.agg(['size', nps]))

# ---- tickets
t = tous('tickets')
def dte(x):
    iso = x.str.contains('T', na=False)
    out = pd.to_datetime(x.where(iso), format='%Y-%m-%dT%H:%M:%S', errors='coerce')
    return out.fillna(pd.to_datetime(x.where(~iso), format='%d/%m/%Y %H:%M', errors='coerce'))
t['ouv'] = dte(t.date_ouverture)
t['an'] = t.ouv.dt.year; t['mois'] = t.ouv.dt.to_period('M')
print('\n== tickets par an', t.groupby('an').size())
print(t[t.ouv >= '2025-10-01'].groupby('mois').size())
t['jour']=t.ouv.dt.date
print('moyenne/jour janv 2026 :', round(t[(t.ouv>='2026-01-01')&(t.ouv<'2026-02-01')].groupby('jour').size().mean(),1), ' fev :', round(t[t.ouv>='2026-02-02'].groupby('jour').size().mean(),1))
c = v.groupby('an').id_commande.nunique()
print('tickets pour 100 commandes :', (100 * t.groupby('an').size() / c).round(1))
t['clo'] = dte(t.date_cloture)
t['h'] = (t.clo - t.ouv).dt.total_seconds() / 3600
print('délai médian (h) :', t.groupby('an').h.median().round(1))
t['cs'] = num(t.satisfaction.where(t.satisfaction != '', t.get('csat', '')) if 'csat' in t else t.satisfaction)
print('CSAT % 4-5 :', t.groupby('an').cs.apply(lambda s: round(100 * (s.dropna() >= 4).mean(), 1)))

print('\n==== repères complémentaires')
vit = ['PEM-BLD-600', 'PEM-BLD-800', 'PEM-HAC-300']
f7 = v[v.sku.isin(vit) & (v.date >= '2025-03-01')]
print('Vitalis F07 vendus :', f7.quantite.sum(), 'retournés :', f7.qr.sum(), 'non retournés :', f7.quantite.sum() - f7.qr.sum(),
      'dont blenders :', (f7[f7.sku != 'PEM-HAC-300'].quantite.sum() - f7[f7.sku != 'PEM-HAC-300'].qr.sum()))
f3 = v[v.sku.isin(vit) & (v.date < '2025-03-01') & (v.date >= '2024-01-01')]
print('Vitalis F03 2024-02/2025 taux :', round(100 * f3.qr.sum() / f3.quantite.sum(), 1), ' F07 :', round(100 * f7.qr.sum() / f7.quantite.sum(), 1))
print('Blender 600 retours avant 03/2025 (toutes années) :', v[(v.sku == 'PEM-BLD-600') & (v.date < '2025-03-01')].qr.sum())
# contribution à la hausse 2024 → 2025
for an in (2024, 2025):
    x = v[v.an == an]; print(an, 'unités retournées Vitalis', x[x.sku.isin(vit)].qr.sum(), 'autres', x[~x.sku.isin(vit)].qr.sum(), 'unités', x.quantite.sum())
# NPS 2025 par région et Vitalis F07
nn = n.merge(v.drop_duplicates('id_commande')[['id_commande', 'ville_livraison', 'canal']], on='id_commande', how='left')
nn['region'] = nn.ville_livraison.map(vil).fillna('Magasin')
print(nn[nn.an.isin([2024, 2025])].groupby(['region', 'an']).score.apply(nps).unstack())
cv = set(f7.id_commande)
print('NPS 2025 commandes avec Vitalis F07 :', nps(nn[(nn.an == 2025) & nn.id_commande.isin(cv)].score), 'n=', ((nn.an == 2025) & nn.id_commande.isin(cv)).sum(),
      ' autres :', nps(nn[(nn.an == 2025) & ~nn.id_commande.isin(cv)].score))
print('NPS 2025 hors Vitalis F07 et hors Sud livré :', nps(nn[(nn.an == 2025) & ~nn.id_commande.isin(cv) & (nn.region != 'Sud')].score))
# CA
print('CA 2025 (MDH) :', round(v[v.an == 2025].ca.sum() / 1e6, 1), 'montant remboursé 2025 :', round(num(r.montant).groupby(rr.an if False else r.date_retour.str[:4]).sum() / 1e6, 2).to_dict())
cl = pd.read_csv(f'{S}/crm/clients.csv', dtype=str)
print('clients :', len(cl), 'doublons email normalisé :', cl.email.str.lower().duplicated().sum())
print('notes avis > 5 (non convertis) :', (num(a.note) > 5).sum())
print('livraisons : événements en double :', tous('livraisons', 'jsonl').duplicated(['id_commande', 'evenement', 'horodatage']).sum())
