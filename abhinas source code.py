import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
import warnings
import os
 
warnings.filterwarnings("ignore")
 
# STEP 1 – GENERATE SYNTHETIC REAL ESTATE DATA
np.random.seed(42)
 
N = 1000
 
property_types  = ["Apartment", "Villa", "Independent House", "Studio", "Penthouse"]
locations       = ["Downtown", "Suburbs", "North Zone", "South Zone", "East Zone", "West Zone"]
furnishing      = ["Furnished", "Semi-Furnished", "Unfurnished"]
age_groups      = ["New (0-2 yrs)", "Recent (3-5 yrs)", "Moderate (6-10 yrs)", "Old (10+ yrs)"]
 
months = pd.date_range(start="2022-01-01", end="2023-12-31", freq="D")
dates  = np.random.choice(months, N)
 
base_prices = {
    "Downtown": 12000, "Suburbs": 6500, "North Zone": 8000,
    "South Zone": 7500, "East Zone": 7000, "West Zone": 9000
}
 
loc_choices  = np.random.choice(locations, N)
type_choices = np.random.choice(property_types, N)
furn_choices = np.random.choice(furnishing, N)
age_choices  = np.random.choice(age_groups, N)
 
bedrooms   = np.random.choice([1, 2, 3, 4, 5], N, p=[0.15, 0.30, 0.30, 0.15, 0.10])
bathrooms  = np.clip(bedrooms + np.random.randint(-1, 2, N), 1, 5)
area_sqft  = bedrooms * np.random.uniform(350, 550, N)
 
price_per_sqft = np.array([base_prices[l] for l in loc_choices])
price_per_sqft = price_per_sqft * np.random.uniform(0.8, 1.4, N)
 
furn_mult = np.where(furn_choices == "Furnished", 1.15,
            np.where(furn_choices == "Semi-Furnished", 1.07, 1.0))
age_mult  = np.where(age_choices == "New (0-2 yrs)", 1.10,
            np.where(age_choices == "Recent (3-5 yrs)", 1.05,
            np.where(age_choices == "Moderate (6-10 yrs)", 0.95, 0.85)))
 
sale_price = (area_sqft * price_per_sqft * furn_mult * age_mult / 1000).round(2)
 
df = pd.DataFrame({
    "PropertyID":    [f"PROP{str(i).zfill(5)}" for i in range(N)],
    "Date":          dates,
    "Location":      loc_choices,
    "PropertyType":  type_choices,
    "Bedrooms":      bedrooms,
    "Bathrooms":     bathrooms,
    "Area_SqFt":     area_sqft.round(0).astype(int),
    "Furnishing":    furn_choices,
    "PropertyAge":   age_choices,
    "PricePerSqFt":  price_per_sqft.round(2),
    "SalePrice_L":   sale_price,   # in Lakhs
})
 
df["Date"]      = pd.to_datetime(df["Date"])
df["Month"]     = df["Date"].dt.month
df["MonthName"] = df["Date"].dt.strftime("%b")
df["Year"]      = df["Date"].dt.year
 
# ─────────────────────────────────────────────
# STEP 2 – DATA CLEANING & PREPROCESSING
# ─────────────────────────────────────────────
print("=" * 55)
print("   REAL ESTATE DATA ANALYSIS")
print("=" * 55)
print(f"\nDataset Shape   : {df.shape}")
print(f"Missing Values  : {df.isnull().sum().sum()}")
print(f"Duplicate Rows  : {df.duplicated().sum()}")
 
# Remove outliers using IQR
Q1, Q3 = df["SalePrice_L"].quantile(0.25), df["SalePrice_L"].quantile(0.75)
IQR = Q3 - Q1
df = df[(df["SalePrice_L"] >= Q1 - 1.5*IQR) & (df["SalePrice_L"] <= Q3 + 1.5*IQR)]
print(f"After Cleaning  : {df.shape[0]} records retained")
 
# ─────────────────────────────────────────────
# STEP 3 – EXPLORATORY DATA ANALYSIS & KPIs
# ─────────────────────────────────────────────
print("\n--- KEY PERFORMANCE INDICATORS ---")
print(f"Total Properties Analyzed : {len(df)}")
print(f"Median Sale Price         : ₹{df['SalePrice_L'].median():.2f} Lakhs")
print(f"Average Sale Price        : ₹{df['SalePrice_L'].mean():.2f} Lakhs")
print(f"Avg Price per Sq Ft       : ₹{df['PricePerSqFt'].mean():.0f}")
print(f"Most Listed Location      : {df['Location'].value_counts().idxmax()}")
print(f"Most Common Property Type : {df['PropertyType'].value_counts().idxmax()}")
 
loc_revenue = df.groupby("Location")["SalePrice_L"].sum().sort_values(ascending=False)
print("\n--- TOTAL SALE VALUE BY LOCATION (₹ Lakhs) ---")
print(loc_revenue.to_string())
 
# ─────────────────────────────────────────────
# STEP 4 – VISUALIZATION (DASHBOARD)
# ─────────────────────────────────────────────
sns.set_theme(style="whitegrid", palette="muted")
COLORS = ["#1F4E79","#2E75B6","#4BACC6","#70AD47","#ED7D31","#9E480E"]
 
fig = plt.figure(figsize=(20, 14))
fig.patch.set_facecolor("#F4F8FB")
gs  = gridspec.GridSpec(3, 3, figure=fig, hspace=0.45, wspace=0.38)
 
fig.suptitle("Real Estate Data Analysis — Dashboard Overview",
             fontsize=18, fontweight="bold", color="#1F4E79", y=0.98)
 
# 1. Avg Price by Location
ax1 = fig.add_subplot(gs[0, 0])
loc_avg = df.groupby("Location")["SalePrice_L"].mean().sort_values()
bars = ax1.barh(loc_avg.index, loc_avg.values, color=COLORS[:len(loc_avg)])
ax1.set_title("Avg Sale Price by Location (₹ L)", fontweight="bold", color="#1F4E79")
ax1.set_xlabel("₹ Lakhs")
for bar, val in zip(bars, loc_avg.values):
    ax1.text(val + 0.5, bar.get_y() + bar.get_height()/2,
             f"₹{val:.0f}L", va="center", fontsize=8)
 
# 2. Monthly Price Trend
ax2 = fig.add_subplot(gs[0, 1])
monthly = df.groupby(["Year","Month"])["SalePrice_L"].mean().reset_index()
monthly["period"] = monthly["Year"].astype(str) + "-" + monthly["Month"].astype(str).str.zfill(2)
monthly = monthly.sort_values("period")
ax2.plot(range(len(monthly)), monthly["SalePrice_L"], color="#2E75B6", linewidth=2, marker="o", markersize=4)
ax2.fill_between(range(len(monthly)), monthly["SalePrice_L"], alpha=0.15, color="#2E75B6")
ax2.set_title("Monthly Avg Price Trend (₹ L)", fontweight="bold", color="#1F4E79")
ax2.set_xlabel("Month Index")
ax2.set_ylabel("₹ Lakhs")
ax2.set_xticks([])
 
# 3. Property Type Distribution
ax3 = fig.add_subplot(gs[0, 2])
type_counts = df["PropertyType"].value_counts()
wedges, texts, autotexts = ax3.pie(
    type_counts.values, labels=type_counts.index,
    autopct="%1.1f%%", colors=COLORS, startangle=140,
    textprops={"fontsize": 8})
ax3.set_title("Property Type Distribution (%)", fontweight="bold", color="#1F4E79")
 
# 4. Price Distribution Histogram
ax4 = fig.add_subplot(gs[1, 0])
ax4.hist(df["SalePrice_L"], bins=30, color="#2E75B6", edgecolor="white", alpha=0.85)
ax4.axvline(df["SalePrice_L"].median(), color="#ED7D31", linewidth=2,
            linestyle="--", label=f"Median ₹{df['SalePrice_L'].median():.0f}L")
ax4.set_title("Sale Price Distribution", fontweight="bold", color="#1F4E79")
ax4.set_xlabel("₹ Lakhs")
ax4.set_ylabel("Frequency")
ax4.legend(fontsize=8)
 
# 5. Bedrooms vs Avg Price
ax5 = fig.add_subplot(gs[1, 1])
bed_price = df.groupby("Bedrooms")["SalePrice_L"].mean()
ax5.bar(bed_price.index, bed_price.values, color=COLORS[:len(bed_price)], edgecolor="white")
ax5.set_title("Avg Price by No. of Bedrooms", fontweight="bold", color="#1F4E79")
ax5.set_xlabel("Bedrooms")
ax5.set_ylabel("₹ Lakhs")
for x, y in zip(bed_price.index, bed_price.values):
    ax5.text(x, y + 0.5, f"₹{y:.0f}L", ha="center", fontsize=8)
 
# 6. Furnishing vs Avg Price
ax6 = fig.add_subplot(gs[1, 2])
furn_price = df.groupby("Furnishing")["SalePrice_L"].mean().sort_values(ascending=False)
ax6.bar(furn_price.index, furn_price.values, color=["#1F4E79","#2E75B6","#4BACC6"], edgecolor="white")
ax6.set_title("Avg Price by Furnishing Status", fontweight="bold", color="#1F4E79")
ax6.set_ylabel("₹ Lakhs")
for x, y in zip(furn_price.index, furn_price.values):
    ax6.text(x, y + 0.3, f"₹{y:.0f}L", ha="center", fontsize=9)
 
# 7. Correlation Heatmap
ax7 = fig.add_subplot(gs[2, 0])
corr_cols = ["SalePrice_L","Area_SqFt","Bedrooms","Bathrooms","PricePerSqFt"]
corr = df[corr_cols].corr()
sns.heatmap(corr, annot=True, fmt=".2f", cmap="Blues", ax=ax7,
            annot_kws={"size":8}, linewidths=0.5, square=True)
ax7.set_title("Feature Correlation Heatmap", fontweight="bold", color="#1F4E79")
ax7.tick_params(axis='x', rotation=30, labelsize=7)
ax7.tick_params(axis='y', rotation=0, labelsize=7)
 
# 8. Area vs Price Scatter
ax8 = fig.add_subplot(gs[2, 1])
scatter_colors = [COLORS[list(locations).index(l) % len(COLORS)] for l in df["Location"]]
ax8.scatter(df["Area_SqFt"], df["SalePrice_L"], c=scatter_colors, alpha=0.4, s=15)
ax8.set_title("Area (Sq Ft) vs Sale Price", fontweight="bold", color="#1F4E79")
ax8.set_xlabel("Area (Sq Ft)")
ax8.set_ylabel("₹ Lakhs")
 
# 9. Property Age vs Avg Price
ax9 = fig.add_subplot(gs[2, 2])
age_order = ["New (0-2 yrs)", "Recent (3-5 yrs)", "Moderate (6-10 yrs)", "Old (10+ yrs)"]
age_price  = df.groupby("PropertyAge")["SalePrice_L"].mean().reindex(age_order)
bars9 = ax9.bar(range(len(age_price)), age_price.values,
                color=["#1F4E79","#2E75B6","#4BACC6","#A9C4E2"], edgecolor="white")
ax9.set_xticks(range(len(age_price)))
ax9.set_xticklabels(["0-2y","3-5y","6-10y","10+y"], fontsize=9)
ax9.set_title("Avg Price by Property Age", fontweight="bold", color="#1F4E79")
ax9.set_ylabel("₹ Lakhs")
for bar, val in zip(bars9, age_price.values):
    ax9.text(bar.get_x() + bar.get_width()/2, val + 0.3,
             f"₹{val:.0f}L", ha="center", fontsize=8)
 
os.makedirs("/home/claude/outputs", exist_ok=True)
plt.savefig("/home/claude/outputs/real_estate_dashboard.png", dpi=150, bbox_inches="tight",
            facecolor=fig.get_facecolor())
plt.close()
 
# ─────────────────────────────────────────────
# STEP 5 – FEATURE ANALYSIS CHART (Fig 3)
# ─────────────────────────────────────────────
fig2, axes = plt.subplots(2, 3, figsize=(18, 10))
fig2.patch.set_facecolor("#F4F8FB")
fig2.suptitle("Real Estate — Property & Price Feature Analysis",
              fontsize=16, fontweight="bold", color="#1F4E79", y=1.01)
 
# Top 5 Locations by Total Sale Value
ax = axes[0, 0]
top_loc = df.groupby("Location")["SalePrice_L"].sum().sort_values(ascending=False).head(6)
ax.bar(top_loc.index, top_loc.values, color=COLORS, edgecolor="white")
ax.set_title("Total Sale Value by Location (₹ L)", fontweight="bold", color="#1F4E79")
ax.set_xlabel("Location")
ax.set_ylabel("₹ Lakhs")
ax.tick_params(axis="x", rotation=25)
 
# Price per SqFt by Location (heatmap-style)
ax = axes[0, 1]
loc_ppsf = df.groupby("Location")["PricePerSqFt"].mean().sort_values(ascending=False)
ax.barh(loc_ppsf.index, loc_ppsf.values, color=COLORS[:len(loc_ppsf)])
ax.set_title("Avg Price per Sq Ft by Location", fontweight="bold", color="#1F4E79")
ax.set_xlabel("₹ per Sq Ft")
for i, (loc, val) in enumerate(loc_ppsf.items()):
    ax.text(val + 50, i, f"₹{val:.0f}", va="center", fontsize=8)
 
# Box plot: Price by Property Type
ax = axes[0, 2]
df.boxplot(column="SalePrice_L", by="PropertyType", ax=ax,
           boxprops=dict(color="#1F4E79"),
           whiskerprops=dict(color="#2E75B6"),
           medianprops=dict(color="#ED7D31", linewidth=2),
           flierprops=dict(marker="o", color="#4BACC6", markersize=3))
ax.set_title("Price Distribution by Property Type", fontweight="bold", color="#1F4E79")
ax.set_xlabel("Property Type")
ax.set_ylabel("₹ Lakhs")
ax.tick_params(axis="x", rotation=25)
plt.sca(ax)
plt.title("Price Distribution by Property Type")
 
# Top 5 Customers (Properties) by Revenue
ax = axes[1, 0]
top5 = df.nlargest(5, "SalePrice_L")[["PropertyID","SalePrice_L"]]
ax.bar(top5["PropertyID"], top5["SalePrice_L"], color=COLORS[:5], edgecolor="white")
ax.set_title("Top 5 Properties by Sale Price", fontweight="bold", color="#1F4E79")
ax.set_ylabel("₹ Lakhs")
ax.tick_params(axis="x", rotation=20, labelsize=8)
for x, (pid, val) in enumerate(zip(top5["PropertyID"], top5["SalePrice_L"])):
    ax.text(x, val + 0.3, f"₹{val:.0f}L", ha="center", fontsize=8)
 
# Revenue by Furnishing
ax = axes[1, 1]
furn_rev = df.groupby("Furnishing")["SalePrice_L"].sum()
ax.pie(furn_rev.values, labels=furn_rev.index, autopct="%1.1f%%",
       colors=["#1F4E79","#4BACC6","#70AD47"], startangle=90,
       textprops={"fontsize": 9})
ax.set_title("Revenue Share by Furnishing (%)", fontweight="bold", color="#1F4E79")
 
# Listings per Month (trend)
ax = axes[1, 2]
listings = df.groupby(["Year","Month"]).size().reset_index(name="Count")
listings["period"] = listings["Year"].astype(str) + "-" + listings["Month"].astype(str).str.zfill(2)
listings = listings.sort_values("period")
ax.plot(range(len(listings)), listings["Count"], color="#ED7D31", linewidth=2, marker="s", markersize=4)
ax.fill_between(range(len(listings)), listings["Count"], alpha=0.15, color="#ED7D31")
ax.set_title("Monthly Property Listings Trend", fontweight="bold", color="#1F4E79")
ax.set_xlabel("Month Index")
ax.set_ylabel("No. of Listings")
ax.set_xticks([])
 
plt.tight_layout()
plt.savefig("/home/claude/outputs/real_estate_feature_analysis.png", dpi=150,
            bbox_inches="tight", facecolor=fig2.get_facecolor())
plt.close()
 
print("\n✓ Dashboard saved  → real_estate_dashboard.png")
print("✓ Feature chart saved → real_estate_feature_analysis.png")
print("\nAnalysis Complete.")