"""Advanced analytics: observed cohorts, clustering benchmark and temporal prediction."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score, roc_auc_score, average_precision_score
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from segmentation import aggregate

def cohorts(t):
    x=t[['customer_id','date']].copy()
    x['month']=x.date.dt.to_period('M')
    x['cohort']=x.groupby('customer_id').month.transform('min')
    x['age']=x.month.astype('int64')-x.cohort.astype('int64')
    counts=x.groupby(['cohort','age']).customer_id.nunique().unstack()
    result=counts.div(counts[0],axis=0)
    for c in result.index:
        for age in result.columns:
            if c+int(age)<=x.month.max() and pd.isna(result.loc[c,age]):
                result.loc[c,age]=0.
    result.index=result.index.astype(str)
    return result

def benchmark(c):
    x=c.sample(min(2000,len(c)),random_state=42).copy()
    if len(x)<4: raise ValueError('Need at least four customers.')
    z=StandardScaler().fit_transform(np.log1p(x[['recency','frequency','monetary']]))
    rows=[]
    models=[(f'KMeans {k}',KMeans(n_clusters=k,n_init=10,random_state=42)) for k in range(2,min(9,len(x)))]
    models += [('Hierarchical',AgglomerativeClustering(n_clusters=3)),('DBSCAN',DBSCAN(eps=.65,min_samples=5))]
    for name,model in models:
        labels=model.fit_predict(z)
        mask=labels!=-1
        n=len(set(labels[mask]))
        score=silhouette_score(z[mask],labels[mask]) if 1<n<mask.sum() else np.nan
        rows.append(dict(model=name,clusters=n,silhouette=score,coverage=mask.mean(),inertia=getattr(model,'inertia_',np.nan)))
    p=PCA(n_components=2).fit_transform(z)
    x['PC1'],x['PC2']=p[:,0],p[:,1]
    return pd.DataFrame(rows),x

def snapshot(t, cutoff, horizon=30):
    past=t[t.date<=cutoff]
    future=t[(t.date>cutoff)&(t.date<=cutoff+pd.Timedelta(days=horizon))]
    c=aggregate(past,cutoff)
    c['future_sales']=c.customer_id.map(future.groupby('customer_id').amount.sum()).fillna(0.)
    c['inactive']=(c.future_sales==0).astype(int)
    return c

def predict(t,horizon=30):
    end=t.date.max()
    h=pd.Timedelta(days=horizon)
    train=snapshot(t,end-2*h,horizon)
    test=snapshot(t,end-h,horizon)
    features=['recency','frequency','monetary']
    if len(train)<30 or len(test)<20 or train.inactive.nunique()<2 or test.inactive.nunique()<2:
        raise ValueError('Insufficient historical coverage or outcome diversity for temporal validation.')
    clf=RandomForestClassifier(n_estimators=100,min_samples_leaf=5,random_state=42,class_weight='balanced')
    reg=RandomForestRegressor(n_estimators=100,min_samples_leaf=5,random_state=42)
    clf.fit(train[features],train.inactive)
    reg.fit(train[features],train.future_sales)
    p=clf.predict_proba(test[features])[:,1]
    pred=reg.predict(test[features])
    metrics={'ROC AUC':roc_auc_score(test.inactive,p),'Average precision':average_precision_score(test.inactive,p),'Inactive prevalence':test.inactive.mean(),'Revenue MAE':np.abs(pred-test.future_sales).mean(),'Baseline MAE':np.abs(train.future_sales.median()-test.future_sales).mean()}
    current=aggregate(t,end)
    current['inactivity_probability']=clf.predict_proba(current[features])[:,1]
    current['forecast_gross_sales']=reg.predict(current[features])
    return metrics,current.sort_values('inactivity_probability',ascending=False)
