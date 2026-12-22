"""SegmentIQ: Python-native Streamlit dashboard."""
from pathlib import Path
import pandas as pd
import streamlit as st
from advanced_analytics import cohorts, benchmark, predict
from segmentation import validate, aggregate, rfm, cluster, summary, segment_summary, safe_csv

st.set_page_config(page_title="SegmentIQ | Customer Intelligence", page_icon="📊", layout="wide")
DATA = Path(__file__).parent / "data" / "sample_transactions.csv"

@st.cache_data
def demo():
    return validate(pd.read_csv(DATA, dtype={"customer_id":"string", "order_id":"string"}))

def analyze(t, end, model, k):
    c=aggregate(t,end)
    if model=="K-means clustering":
        result=cluster(c,k)
        return result.customers, result
    return rfm(c), None

def rupee(x):
    return f"₹{x:,.0f}"

st.sidebar.title("SegmentIQ")
st.sidebar.caption("CUSTOMER INTELLIGENCE")
page=st.sidebar.radio("Workspace",["Overview","Segments","Customer explorer","Campaign planner","Data studio","Retention","ML laboratory","Predictive analytics","Methodology"])
uploaded=st.sidebar.file_uploader("Upload transactions (CSV)", type=["csv"], help="Use anonymized transaction data. See Data studio for schema.")
st.sidebar.caption("Python · Pandas · scikit-learn · Streamlit")
try:
    if uploaded:
        t,quality=validate(pd.read_csv(uploaded,dtype=str))
        source="Uploaded CSV"
    else:
        t,quality=demo();source="Synthetic demo"
except (ValueError,pd.errors.ParserError,UnicodeDecodeError) as e:
    st.error(f"Could not load dataset: {e}");st.stop()

st.title("SegmentIQ — Customer Intelligence")
st.caption(f"{source} · Interactive customer analytics · Historical gross sales")
with st.container(border=True):
    f1,f2,f3,f4=st.columns(4)
    earliest=t["date"].min().date();latest=t["date"].max().date()
    period=f1.date_input("Date range",value=(earliest,latest),min_value=earliest,max_value=latest,key=f"dates-{earliest}-{latest}")
    regions=f2.multiselect("Regions",sorted(t["region"].unique().tolist()),default=[],placeholder="All regions")
    model=f3.selectbox("Segmentation model",["RFM scoring","K-means clustering"])
    k=f4.selectbox("Number of clusters",[3,4,5,6,7,8],index=1,disabled=model!="K-means clustering")
if len(period)!=2:
    st.info("Select both a start and end date.");st.stop()
start,end=period
selected=t.loc[t["date"].between(pd.Timestamp(start),pd.Timestamp(end))]
if regions: selected=selected.loc[selected["region"].isin(regions)]
if selected.empty:
    st.warning("No transactions match your selected filters.");st.stop()
customers,diagnostics=analyze(selected,end,model,k)
segments=segment_summary(customers)
metrics=summary(customers)

if page=="Overview":
    st.header("Customer overview")
    a,b,c,d=st.columns(4)
    a.metric("Total customers",f"{metrics['customers']:,}")
    b.metric("Gross sales",rupee(metrics["revenue"]))
    c.metric("Average order value",rupee(metrics["aov"]),help=f"{metrics['orders']:,} distinct customer orders")
    d.metric("Repeat purchase rate",f"{metrics['repeat_rate']:.1%}")
    left,right=st.columns([3,2])
    with left:
        st.subheader("Revenue trend")
        monthly=selected.set_index("date")["amount"].resample("MS").sum().rename("Gross sales")
        st.line_chart(monthly)
    with right:
        st.subheader("Customer distribution")
        st.bar_chart(segments.set_index("segment")["customers"],horizontal=True)
    left,right=st.columns(2)
    with left:
        st.subheader("Revenue by segment")
        st.bar_chart(segments.set_index("segment")["revenue"],horizontal=True)
    with right:
        st.subheader("Recency vs. value")
        st.scatter_chart(customers,x="recency",y="monetary",color="segment")
    st.subheader("Segment performance")
    st.dataframe(segments,hide_index=True,width="stretch",column_config={"revenue_share":st.column_config.NumberColumn("Revenue share",format="percent"),"repeat_rate":st.column_config.NumberColumn("Repeat rate",format="percent"),"revenue":st.column_config.NumberColumn("Gross sales",format="₹%.2f")})

elif page=="Segments":
    st.header("Customer segments")
    for i in range(0,len(segments),3):
        cols=st.columns(3)
        for j,(_,r) in enumerate(segments.iloc[i:i+3].iterrows()):
            with cols[j].container(border=True):
                st.subheader(r["segment"])
                st.metric("Customers",f"{r['customers']:,}")
                st.metric("Historical revenue",rupee(r["revenue"]))
                st.caption(f"Average recency: {r['avg_recency']:.0f} days")
                st.caption(f"Repeat customers: {r['repeat_rate']:.1%}")
                st.write(r["strategy"])
    st.subheader("Segment distribution")
    st.bar_chart(segments.set_index("segment")["revenue"])
    if diagnostics and diagnostics.silhouette is not None:
        st.metric("Sampled silhouette",f"{diagnostics.silhouette:.3f}")
        st.caption(f"{diagnostics.clusters} effective clusters · {diagnostics.iterations} iterations")

elif page=="Customer explorer":
    st.header("Customer explorer")
    a,b,c=st.columns(3)
    query=a.text_input("Search customer ID")
    chosen=b.selectbox("Segment",["All"]+segments["segment"].tolist())
    order=c.selectbox("Sort by",["Highest spend","Recent purchase","Most orders"])
    view=customers.copy()
    if query:view=view[view["customer_id"].str.contains(query,case=False,regex=False)]
    if chosen!="All":view=view[view["segment"]==chosen]
    key={"Highest spend":"monetary","Recent purchase":"recency","Most orders":"frequency"}[order]
    view=view.sort_values(key,ascending=key=="recency")
    st.dataframe(view[["customer_id","segment","region","recency","frequency","monetary","rfm_score"]],hide_index=True,width="stretch")
    st.download_button("Export filtered customers",safe_csv(view),"segmentiq_customers.csv","text/csv")
    if not view.empty:
        cid=st.selectbox("Inspect customer",view["customer_id"].tolist())
        row=view.loc[view["customer_id"]==cid].iloc[0]
        a,b,c,d=st.columns(4)
        a.metric("Recency",f"{row.recency} days");b.metric("Orders",row.frequency);c.metric("Spend",rupee(row.monetary));d.metric("RFM score",row.rfm_score)
        st.write(row.strategy)
        st.dataframe(selected.loc[selected["customer_id"]==cid].sort_values("date",ascending=False),hide_index=True,width="stretch")

elif page=="Campaign planner":
    st.header("Campaign planner")
    st.caption("What-if scenario, not a prediction or profit forecast.")
    chosen=st.selectbox("Target segment",segments["segment"].tolist())
    r=segments.loc[segments["segment"]==chosen].iloc[0]
    a,b,c=st.columns(3)
    conversion=a.slider("Assumed conversion rate (%)",0.,100.,12.,step=1.)/100
    unit_cost=b.number_input("Contact cost per customer (INR)",min_value=0.,value=35.,step=5.)
    value=c.number_input("Expected order value (INR)",min_value=0.,value=float(round(r.revenue/r.orders,2)),key=f"aov-{chosen}",step=10.)
    count=int(r.customers); response=count*conversion; cost=count*unit_cost; revenue=response*value
    a,b,c,d=st.columns(4)
    a.metric("Audience size",f"{count:,}");b.metric("Expected response",f"{response:,.1f}");c.metric("Gross revenue",rupee(revenue));d.metric("Campaign cost",rupee(cost))
    st.metric("Revenue less contact cost",rupee(revenue-cost))
    st.write("Suggested action:",r.strategy)
    st.info("Revenue less contact cost excludes product costs, discounts, taxes and other expenses; it is not profit.")

elif page=="Data studio":
    st.header("Data studio")
    st.write("Load your own anonymized CSV using the sidebar. Uploaded data is sent to the running Streamlit server for analysis and is not written by the app to a database. Upload anonymized data only.")
    cols=st.columns(4)
    for col,(label,value) in zip(cols,quality.items()):
        col.metric(label.replace("_"," ").title(),value)
    st.markdown("**Required:** customer_id, order_id, date, amount (or quantity + unit_price). Optional: region, category. Use ISO dates and positive values.")
    st.dataframe(t.head(100),hide_index=True,width="stretch")
    st.download_button("Download sample CSV",DATA.read_bytes(),"sample_transactions.csv","text/csv")
    st.download_button("Export current segmentation",safe_csv(customers),"segmentiq_rfm.csv","text/csv")

elif page=="Retention":
    st.header("Monthly cohort retention")
    st.caption("Cohorts use first observed purchase within the selected data, not necessarily first lifetime purchase.")
    retention=cohorts(selected)
    st.dataframe(retention.style.format("{:.1%}",na_rep="—"))
    st.download_button("Export retention",safe_csv(retention.reset_index()),"retention.csv")
elif page=="ML laboratory":
    st.header("Clustering model comparison")
    st.caption("Standardized log RFM; up to 2,000 sampled customers. DBSCAN silhouette excludes noise; compare coverage too.")
    try:
        scores,projection=benchmark(customers)
        st.dataframe(scores,hide_index=True)
        st.line_chart(scores[scores.model.str.startswith("KMeans")].set_index("model")["inertia"])
        st.scatter_chart(projection,x="PC1",y="PC2",color="segment")
    except ValueError as e:
        st.warning(str(e))
elif page=="Predictive analytics":
    st.header("Future inactivity and gross sales")
    st.caption("Temporal holdout; inactivity means no purchase in the next horizon, not permanent churn. Forecast is not lifetime value.")
    horizon=st.selectbox("Forecast horizon (days)",[30,60,90])
    if st.button("Train and evaluate models"):
        try:
            evaluation,forecast=predict(selected,horizon)
            st.dataframe(pd.DataFrame([evaluation]),hide_index=True)
            st.dataframe(forecast,hide_index=True)
            st.download_button("Export predictions",safe_csv(forecast),"predictions.csv")
        except ValueError as e:
            st.warning(str(e))
else:
    st.header("Segmentation methodology")
    st.markdown("""**RFM scoring:** Recency is days since last purchase as of the selected end date plus one day. Frequency counts distinct orders; Monetary sums positive sales. Tie-aware percentile scores range from 1 to 5. Six rules assign interpretable segments.

**K-means:** Apply log1p to RFM metrics, standardize features and fit scikit-learn KMeans with fixed seed (42), 10 initializations and up to 100 iterations. Clusters are ordered by mean spend. Silhouette is an estimate using up to 1,000 sampled customers.

**Limitations:** Results describe historical gross positive sales, not net revenue. Refunds and nonpositive values are excluded. Relative scores recalculate when filters change. Synthetic demo data is for illustration, not evidence of business impact. The predictive analytics page estimates horizon-specific inactivity and gross sales, not permanent churn or lifetime value.""")
    if diagnostics:
        st.write({"effective_clusters":diagnostics.clusters,"iterations":diagnostics.iterations,"silhouette":diagnostics.silhouette})
st.sidebar.caption("Portfolio project · Suraj Kumar")
