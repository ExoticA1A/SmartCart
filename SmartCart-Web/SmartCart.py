import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path
from datetime import date
from itertools import combinations
import math

# Website configuration
st.set_page_config(page_title="SmartCart", page_icon="🛒", layout="wide", initial_sidebar_state="expanded")

# Website styling with HTML and CSS: Adjust to Streamlit's selected light or dark theme
# Native components retain their theme colors. Only the hero uses a fixed palette.
st.markdown("""
<style>
.block-container {max-width: 1240px; padding-top: 2.5rem; padding-bottom: 3rem;}
[data-testid="stSidebar"] {border-right: 1px solid color-mix(in srgb, currentColor 12%, transparent);}
[data-testid="stSidebar"] [data-testid="stButton"] button {
    width: 100%; justify-content: flex-start; border-radius: 12px;
    padding: .65rem .9rem; margin: 0; text-align: left;
    transition: background .15s ease, transform .15s ease;
}
[data-testid="stSidebar"] [data-testid="stButton"] button:not([kind="primary"]) {
    background: transparent; border: 1px solid transparent; color: inherit;
}
[data-testid="stSidebar"] [data-testid="stButton"] button:not([kind="primary"]):hover {
    background: color-mix(in srgb, currentColor 8%, transparent);
    border-color: color-mix(in srgb, currentColor 15%, transparent);
}
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"] {
    box-shadow: 0 4px 12px #123e2d30;
}
.smartcart-brand {font-size: 1.65rem; font-weight: 800; color: inherit; letter-spacing: -1px;}
.eyebrow {font-size: .72rem; font-weight: 700; letter-spacing: .13em;
    color: inherit; opacity: .75; text-transform: uppercase; margin-top: 1rem;}
.smartcart-hero {background: linear-gradient(120deg,#103e32,#16805d); color: #ffffff;
    padding: 30px; border-radius: 24px; margin: 8px 0 20px; box-shadow: 0 10px 25px #00000020;}
.smartcart-hero h1 {color: #ffffff; margin: 4px 0; padding: 0; font-size: 3rem; letter-spacing: -2px;}
.smartcart-hero p {color: #deeee5; margin: 8px 0;}
.smartcart-hero .eyebrow {color: #b9dac8; opacity: 1; margin: 0;}
[data-testid="stMetric"] {
    background: color-mix(in srgb, currentColor 4%, transparent);
    border: 1px solid color-mix(in srgb, currentColor 14%, transparent);
    border-radius: 15px; padding: 18px; box-shadow: 0 4px 12px #0000000b;
}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 18px;}
[data-testid="stProgress"] [role="progressbar"] > div {background-color: #16805d;}
.stButton button {border-radius: 10px;}
.stButton button[kind="primary"] {background: #205c43; border-color: #205c43; color: #ffffff;}
.stButton button[kind="primary"] p {color: #ffffff;}
.stButton button[kind="primary"]:disabled {opacity: .45;}
[data-testid="stDataFrame"] {border-radius: 12px; overflow: hidden;}
</style>
""", unsafe_allow_html=True)

# Locate the CSV database in the same folder as the python file
# Use Path(__file__).parent to locate prices.csv in the same folder as this Python file, regardless of where the program is launched.
file_path = Path(__file__).parent / "prices.csv"

# Define the supermarkets supported by SmartCart
stores = ["7-Eleven", "PX Mart", "Carrefour"]

# Define the required columns in the CSV 
price_columns = ["product", "size", "store", "price_ntd"]

# Reading and validating the CSV file
try:
    # use pd.read_csv() to load the database into a Dataframe, where it keeps product names, sizes, and store names as strings.
    df = pd.read_csv(file_path, dtype={"product": str, "size": str, "store": str}, keep_default_na=False)
# Displays an error and stops the program if the CSV cannot be read
except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError) as error:
    st.error(f"Cannot read prices.csv: {error}. Place prices.csv beside finals.py.")
    st.stop()
# Use .issubset() to check that every required column is present in the CSV file.
if not set(price_columns).issubset(df.columns):
    st.error("prices.csv must contain product, size, store and price_ntd columns.")
    st.stop()
for column in ["product", "size", "store"]:
    df[column] = df[column].str.strip()
df["price_ntd"] = pd.to_numeric(df["price_ntd"], errors="coerce")
# Check for repeated product, size and store combinations because .pivot() requires a unique price for each combination.
if df.duplicated(["product", "size", "store"]).any():
    st.error("Duplicate product, size and store records found in prices.csv.")
    st.stop()

# Creating the price comparison table
valid_prices = df[df["store"].isin(stores) & df["product"].ne("") & df["size"].ne("") &
                  df["price_ntd"].map(lambda x: pd.notna(x) and math.isfinite(x) and x > 0)]
# Use .pivot() to transform separate store records into one row per product and size, with each store as a price column.
comparison = valid_prices.pivot(index=["product", "size"], columns="store", values="price_ntd")
comparison = comparison.reindex(columns=stores).reset_index()
comparison.columns.name = None

# Initialize shopping list memory
# Streamlit reruns the script after interactions, so session_state keeps the cart from being reset every time a button is clicked.
if "cart" not in st.session_state:
    st.session_state.cart = {}
if "checkout_version" not in st.session_state:
    st.session_state.checkout_version = 0

# Loading permanent food inventory (compatible with the original inventory.csv)
inventory_path = Path(__file__).parent / "inventory.csv"
inventory_columns = ["Product", "Size", "Quantity", "Purchase Date", "Expiration Date"]
if "inventory" not in st.session_state:
    try:
        if inventory_path.exists():
            inventory_df = pd.read_csv(inventory_path, keep_default_na=False,
                                       dtype={"Product": str, "Size": str, "Purchase Date": str, "Expiration Date": str})
            if "Expiration Date" not in inventory_df:
                inventory_df["Expiration Date"] = ""
            if not set(inventory_columns).issubset(inventory_df.columns):
                raise ValueError("Missing inventory columns")
            quantities = pd.to_numeric(inventory_df["Quantity"], errors="raise")
            if not quantities.map(lambda x: math.isfinite(x) and x > 0 and x == int(x)).all():
                raise ValueError("Inventory quantities must be positive whole numbers")
            inventory_df["Quantity"] = quantities.astype(int)
            st.session_state.inventory = inventory_df[inventory_columns].to_dict("records")
        else:
            st.session_state.inventory = []
    except (OSError, ValueError, pd.errors.ParserError) as error:
        st.error(f"Cannot read inventory.csv: {error}. Back up and check the file before continuing.")
        st.stop()

# Save inventory changes permanently
def save_inventory(items):
    # Write changes to a temporary file first so the existing inventory is not overwritten before the new data is ready.
    temporary_path = inventory_path.with_suffix(".tmp")
    try:
        pd.DataFrame(items, columns=inventory_columns).to_csv(temporary_path, index=False)
        temporary_path.replace(inventory_path)
    except OSError as error:
        st.error(f"Unable to save inventory: {error}")
        return False
    # Update session memory only after the file has been saved successfully.
    st.session_state.inventory = items
    return True

# Calculating remaining dates before each product expires
def days_until_expiration(expiration_date):
    try:
        return (date.fromisoformat(expiration_date) - date.today()).days
    except (ValueError, TypeError):
        return None

# Highlight the cheapest price in each product row
def highlight_cheapest(row):
    # Use .min() to find the lowest available price among the three store columns.
    minimum = row[stores].min()
    # This list comprehension applies green styling to every valid store price equal to the minimum, including tied prices.
    return ["background-color: #d1fae5; color: #166534"
            if column in stores and pd.notna(row[column]) and row[column] == minimum
            else "" for column in row.index]


# Comparing all seven possible supermarket combinations to find optizmized route
def optimize_transportation(cart, comparison, stores, travel_costs):
    # Create an empty list to store each valid shopping strategy and its calculated costs.
    plans = []
    # Use .set_index() to look up prices directly using the product name and package size.
    price_lookup = comparison.set_index(["product", "size"])
    # Use combinations() to generate every possible group of supermarkets.
    for count in range(1, len(stores) + 1):
        for group in combinations(stores, count):
            items = []
            for (product, size), qty in cart.items():
                if (product, size) not in price_lookup.index:
                    break
                prices = price_lookup.loc[(product, size), list(group)].dropna()
                if prices.empty:
                    break
                # Use .idxmin() to identify which supermarket offers the lowest price.
                store = prices.idxmin()
                price = float(prices[store])
                items.append({"Product": product, "Size": size, "Quantity": qty,
                              "Recommended Store": store, "Unit Price": price,
                              "Subtotal": round(price * qty, 2)})
            # Ignore plans that cannot supply every requested item
            if len(items) != len(cart) or not items:
                continue
            groceries = round(sum(item["Subtotal"] for item in items), 2)
            transport = round(sum(travel_costs[store] for store in group), 2)
            plans.append({"Stores": group, "Groceries": groceries,
                          "Transportation": transport,
                          "Total": round(groceries + transport, 2), "Items": items})
    # Sorting by total cost, then number of store visits, then grocery cost
    return sorted(plans, key=lambda plan: (plan["Total"], len(plan["Stores"]), plan["Groceries"]))


# Use an f-string to display NTD amounts with thousands separators and two decimal places.
def money(value):
    return f"NT${value:,.2f}"


# Sidebar navigation: floating-style buttons, with a persistent active page
pages = {"Overview": "⌂  Overview", "Price Comparison": "⌕  Price Comparison",
         "Shopping List": "🛒  Shopping List", "Food Inventory": "▣  Food Inventory"}
# Keep the active page in session state so navigation survives Streamlit reruns.
if "active_page" not in st.session_state:
    st.session_state.active_page = "Overview"

def navigate(destination):
    st.session_state.active_page = destination

with st.sidebar:
    st.markdown('<div class="smartcart-brand">🛒 SmartCart</div>', unsafe_allow_html=True)
    st.caption("Shop smarter. Spend less. Waste less.")
    st.divider()
    st.markdown('<div class="eyebrow">Dashboard</div>', unsafe_allow_html=True)
    for destination, label in pages.items():
        st.button(label, key=f"nav_{destination}", use_container_width=True,
                  type="primary" if st.session_state.active_page == destination else "secondary",
                  on_click=navigate, args=(destination,))
    st.divider()
    st.caption("YOUR SHOPPING LIST")
    st.metric("Packages planned", sum(st.session_state.cart.values()))
    st.caption("SmartCart · Group 7's Final Project")
page = st.session_state.active_page

# Store budget and transport independently of page widgets.
# Streamlit removes widget state when a widget is no longer displayed.
if "saved_budget" not in st.session_state:
    st.session_state.saved_budget = 500
if "saved_travel" not in st.session_state:
    st.session_state.saved_travel = {store: 0.0 for store in stores}

# Copy widget values into separate session variables so they are retained when the widgets are hidden on other pages.
def update_budget():
    st.session_state.saved_budget = st.session_state.budget_input

def update_travel(store):
    st.session_state.saved_travel[store] = st.session_state[f"travel_{store}"]

# Count batches with known expiration dates from today through three days ahead; expired batches are excluded from this count.
inventory = st.session_state.inventory
expiring_soon = sum(days is not None and 0 <= days <= 3
                    for days in [days_until_expiration(item["Expiration Date"]) for item in inventory])
st.caption(f"Dashboard / {page}")

# Overview: live summary of the existing shopping workflow
if page == "Overview":
    st.markdown('<div class="eyebrow">Your shopping companion</div>', unsafe_allow_html=True)
    st.title("Shop a little smarter.")
    st.caption("Your groceries, budget and food stocks all in one place.")
    plans = optimize_transportation(st.session_state.cart, comparison, stores, st.session_state.saved_travel)
    budget = st.session_state.saved_budget
    if plans:
        best = plans[0]
        st.markdown(f"""<div class="smartcart-hero">
        <div class="eyebrow">Estimated shopping cost</div>
        <h1>{money(best['Total'])}</h1>
        <p>Recommended destination: {' + '.join(best['Stores'])}</p>
        <p>Groceries: {money(best['Groceries'])} &nbsp; · &nbsp; Transport: {money(best['Transportation'])}</p>
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""<div class="smartcart-hero"><div class="eyebrow">Your next shopping trip</div>
        <h1>Ready to shop?</h1><p>Open Shopping List to build your cart and discover the best shopping strategy.</p></div>""", unsafe_allow_html=True)
        if st.session_state.cart:
            st.warning("Some cart items have no valid recorded prices.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Shopping list", sum(st.session_state.cart.values()))
    c2.metric("Food in stock", sum(item["Quantity"] for item in inventory))
    c3.metric("Expiring soon (batches)", expiring_soon)
    with st.container(border=True):
        st.subheader("Your budget breakdown")
        if plans:
            cost = best["Total"]
            c1, c2 = st.columns(2)
            c1.metric("Estimated cost", money(cost))
            c2.metric("Remaining budget", money(budget - cost))
            if budget > 0:
                st.progress(min(cost / budget, 1.0))
                st.caption(f"{cost / budget * 100:.1f}% of your {money(budget)} shopping budget")
            if cost > budget:
                st.warning("Your shopping plan exceeds your budget.")
        else:
            st.write(f"Shopping budget: **{money(budget)}**")
            st.caption("Add products to calculate your estimated expenses.")
    c1, c2 = st.columns(2)
    c1.button("Compare grocery prices →", use_container_width=True, on_click=navigate, args=("Price Comparison",))
    c2.button("Plan your shopping →", use_container_width=True, type="primary", on_click=navigate, args=("Shopping List",))
    with st.container(border=True):
        st.subheader("Food to check soon")
        urgent = [(days_until_expiration(item["Expiration Date"]), item) for item in inventory]
        urgent = sorted([(days, item) for days, item in urgent if days is not None and days <= 3], key=lambda pair: pair[0])
        if not urgent:
            st.caption("No batches with recorded dates expiring within three days or already past their date.")
        for days, item in urgent:
            message = f"{item['Product']} ({item['Size']}) · {item['Quantity']} package(s)"
            if days < 0:
                st.error(f"{message} — past recorded expiry by {abs(days)} day(s)")
            else:
                st.warning(f"{message} — expires {'today' if days == 0 else f'in {days} day(s)'}")

# TAB 1: Price comparison page
if page == "Price Comparison":
    st.header("Find the best prices")
    st.caption("Compare the same product and package size across three stores.")
    c1, c2, c3 = st.columns(3)
    # Use .nunique() for distinct products and stores, while len() counts individual price records.
    c1.metric("Products", valid_prices["product"].nunique())
    c2.metric("Supermarkets", valid_prices["store"].nunique())
    c3.metric("Valid price records", len(valid_prices))

    # Implementing the search bar
    search = st.text_input("What are you shopping for?", placeholder="Search milk, bread, eggs...")
    filtered_df = comparison[comparison["product"].str.contains(search.strip(), case=False, regex=False, na=False)]
    st.caption(f"{len(filtered_df)} product/size combinations found")
    if filtered_df.empty:
        st.info("No matching products found.")
    else:
        # Use .style.apply(axis=1) to run the cheapest-price highlighting function on every product row.
        styled_df = filtered_df.style.apply(highlight_cheapest, axis=1)
        styled_df = styled_df.format({store: "{:.2f}" for store in stores}, na_rep="—")
        st.dataframe(styled_df, hide_index=True, use_container_width=True)
        st.caption("Green = cheapest recorded price · All prices in NTD · — = no price available")
        with st.container(border=True):
            st.subheader("Quick add to shopping list")
            options = list(filtered_df[["product", "size"]].itertuples(index=False, name=None))
            c1, c2 = st.columns([3, 1])
            product = c1.selectbox("Product", options, format_func=lambda p: f"{p[0]} ({p[1]})", key="quick_product")
            qty = c2.number_input("Quantity", min_value=1, max_value=100, value=1, key="quick_qty")
            if st.button("＋ Add to shopping list", type="primary"):
                # Use .get(product, 0) to retrieve the existing quantity or return 0 if the product is not yet in the cart.
                st.session_state.cart[product] = st.session_state.cart.get(product, 0) + qty
                st.session_state.quick_notice = f"Added {qty} × {product[0]} to your shopping list."
                st.rerun()
            if "quick_notice" in st.session_state:
                st.success(st.session_state.pop("quick_notice"))
            st.button("Open shopping list →", on_click=navigate, args=("Shopping List",))

# TAB 2: Shopping list, budget and transportation optimization
if page == "Shopping List":
    st.header("Plan your shopping trip")
    if "cart_notice" in st.session_state:
        st.success(st.session_state.pop("cart_notice"))
    product_options = list(comparison[["product", "size"]].itertuples(index=False, name=None))
    st.subheader("1 · Build your shopping list")
    col1, col2 = st.columns([3, 1])
    selected_product = col1.selectbox("Choose a product", product_options,
                                      format_func=lambda p: f"{p[0]} ({p[1]})")
    quantity = col2.number_input("Quantity", min_value=1, max_value=100, value=1)
    if st.button("＋ Add item", type="primary", disabled=not product_options):
        st.session_state.cart[selected_product] = st.session_state.cart.get(selected_product, 0) + quantity
        st.rerun()
    if not st.session_state.cart:
        st.info("Add products to get your personalized shopping recommendation.")
    else:
        for i, (product, qty) in enumerate(list(st.session_state.cart.items())):
            col1, col2, col3 = st.columns([4, 2, 1])
            stock = sum(item["Quantity"] for item in inventory if (item["Product"], item["Size"]) == product)
            col1.write(f"**{product[0]} ({product[1]})**")
            if stock:
                col1.caption(f"Already in inventory: {stock} package(s)")
            col2.write(f"Quantity: {qty}")
            if col3.button("Remove", key=f"remove_{i}"):
                del st.session_state.cart[product]
                st.rerun()
        if st.button("Clear shopping list"):
            st.session_state.cart.clear()
            st.rerun()

    st.divider()
    st.subheader("2 · Set your budget and travel costs")
    budget = st.number_input("Shopping budget (NT$)", min_value=0, value=st.session_state.saved_budget, step=50, key="budget_input", on_change=update_budget)
    st.caption("Enter estimated round-trip transport costs per store. Enter 0 for walking or free transport.")
    travel_costs = {}
    for store, column in zip(stores, st.columns(3)):
        travel_costs[store] = column.number_input(f"{store} (NT$)", min_value=0.0,
                                                value=st.session_state.saved_travel[store], step=5.0, key=f"travel_{store}", on_change=update_travel, args=(store,))

    if st.session_state.cart:
        st.divider()
        st.subheader("3 · Your smart shopping recommendation")
        # Pass the cart and user-entered travel costs into the optimization function to compare all possible store groups.
        plans = optimize_transportation(st.session_state.cart, comparison, stores, travel_costs)
        if not plans:
            st.warning("Some requested products have no valid recorded prices. Remove unavailable items to continue.")
        else:
            # Select the first ranked plan, which has the lowest estimated total cost.
            best_plan = plans[0]
            combined_cost = best_plan["Total"]
            st.markdown(f"""<div class="smartcart-hero"><div class="eyebrow">Best shopping strategy</div>
            <h1>{money(combined_cost)}</h1><p>{' + '.join(best_plan['Stores'])}</p>
            <p>Minimum estimated cost including transportation</p></div>""", unsafe_allow_html=True)
            col1, col2, col3 = st.columns(3)
            col1.metric("Groceries", money(best_plan["Groceries"]))
            col2.metric("Transportation", money(best_plan["Transportation"]))
            col3.metric("Minimum total cost", money(combined_cost))
            # Convert the recommended purchases into a DataFrame showing the store, unit price and subtotal for each product.
            st.dataframe(pd.DataFrame(best_plan["Items"]).style.format({"Unit Price": "{:.2f}", "Subtotal": "{:.2f}"}),
                         hide_index=True, use_container_width=True)

            # Visualize the possible shopping strategies
            # Create a DataFrame containing the cost breakdown of every valid shopping strategy for the chart and table.
            plan_df = pd.DataFrame([{"Shopping Strategy": " + ".join(plan["Stores"]),
                                     "Groceries": plan["Groceries"], "Transportation": plan["Transportation"],
                                     "Total": plan["Total"]} for plan in plans])
            with st.expander("Compare all shopping strategies", expanded=True):
                # Reverse the order so the recommended plan appears at the top.
                chart_data = plan_df.iloc[::-1]
                # Highlight only the first-ranked strategy, even when costs are tied.
                grocery_colors = ["#16805d" if i == 0 else "#b8bec4" for i in chart_data.index]
                transport_colors = ["#e8b76b" if i == 0 else "#e2e5e8" for i in chart_data.index]
                fig, ax = plt.subplots(figsize=(8, 3.5), facecolor="#ffffff")
                ax.set_facecolor("#ffffff")
                ax.tick_params(colors="#24382e")
                ax.barh(chart_data["Shopping Strategy"], chart_data["Groceries"],
                        color=grocery_colors, label="Groceries")
                ax.barh(chart_data["Shopping Strategy"], chart_data["Transportation"],
                        left=chart_data["Groceries"], color=transport_colors, label="Transport")
                # Display the total cost at the end of every bar.
                max_cost = chart_data["Total"].max()
                for i, row in chart_data.iterrows():
                    ax.text(row["Total"] + max_cost * 0.015, row["Shopping Strategy"],
                            f'{row["Total"]:,.2f}', va="center", fontsize=9,
                            color="#16805d" if i == 0 else "#555555",
                            fontweight="bold" if i == 0 else "normal")
                ax.set_xlim(0, max_cost * 1.20)
                ax.get_yticklabels()[-1].set_color("#16805d")
                ax.get_yticklabels()[-1].set_fontweight("bold")
                ax.set_xlabel("Estimated total cost (NTD)", color="#24382e")
                ax.spines[["top", "right"]].set_visible(False)
                ax.legend(handles=[
                    plt.Rectangle((0, 0), 1, 1, color="#16805d", label="Recommended groceries"),
                    plt.Rectangle((0, 0), 1, 1, color="#e8b76b", label="Recommended transport"),
                    plt.Rectangle((0, 0), 1, 1, color="#b8bec4", label="Other groceries"),
                    plt.Rectangle((0, 0), 1, 1, color="#e2e5e8", label="Other transport")
                ], loc="upper center", bbox_to_anchor=(0.5, -0.23), ncol=2, frameon=False, fontsize=8)
                fig.tight_layout()
                st.pyplot(fig)
                plt.close(fig)
                st.dataframe(plan_df.style.format({"Groceries": "{:.2f}", "Transportation": "{:.2f}", "Total": "{:.2f}"}), hide_index=True, use_container_width=True)
                st.caption("Only combinations covering every item are shown. Travel costs are additive estimates, not live route calculations.")

            # Budget and savings use the same transportation-inclusive cost
            st.subheader("4 · Budget and savings")
            remaining_budget = round(budget - combined_cost, 2)
            col1, col2 = st.columns(2)
            col1.metric("Your budget", money(budget))
            col2.metric("Remaining budget", money(remaining_budget))
            if remaining_budget < 0:
                st.error(f"Over budget by {money(abs(remaining_budget))}.")
            else:
                st.success("Your shopping plan is within budget!")
            if budget > 0:
                st.progress(min(combined_cost / budget, 1.0))
                st.caption(f"{combined_cost / budget * 100:.1f}% of budget used")
            single_store_plans = [plan for plan in plans if len(plan["Stores"]) == 1]
            if single_store_plans:
                baseline_store = st.selectbox("Compare savings against", [plan["Stores"][0] for plan in single_store_plans])
                baseline_cost = next(plan["Total"] for plan in single_store_plans if plan["Stores"][0] == baseline_store)
                money_saved = round(baseline_cost - combined_cost, 2)
                col1, col2 = st.columns(2)
                col1.metric(f"Shopping at {baseline_store}", money(baseline_cost))
                col2.metric("Estimated savings", money(money_saved))
                st.caption("Savings include estimated transportation costs.")
            else:
                st.caption("No single store has recorded prices for every item, so single-store savings cannot be calculated.")

            # Complete shopping: confirm quantities, then transfer to inventory
            st.divider()
            with st.expander("5 · Complete shopping", expanded=False):
                st.caption("Confirm what you actually purchased. Expiration dates are optional.")
                purchased_items = []
                version = st.session_state.checkout_version
                for i, item in enumerate(best_plan["Items"]):
                    product_key = (item["Product"], item["Size"])
                    col1, col2 = st.columns(2)
                    actual_qty = col1.number_input(f"Purchased: {item['Product']} ({item['Size']})",
                                                  min_value=0, max_value=int(item["Quantity"]), value=int(item["Quantity"]),
                                                  key=f"qty_{version}_{product_key}_{item['Quantity']}")
                    expiration = col2.date_input(f"Expiry: {item['Product']} ({item['Size']})", value=None,
                                                 key=f"expiry_{version}_{product_key}")
                    if actual_qty > 0:
                        purchased_items.append({"Product": item["Product"], "Size": item["Size"],
                                                "Quantity": actual_qty, "Purchase Date": date.today().isoformat(),
                                                "Expiration Date": expiration.isoformat() if expiration else ""})
                if st.button("✓ Complete shopping", type="primary", disabled=not purchased_items):
                    # This combines newly purchased products with the existing inventory and clear the cart only after saving succeeds.
                    if save_inventory(inventory + purchased_items):
                        st.session_state.cart.clear()
                        st.session_state.checkout_version += 1
                        st.session_state.cart_notice = "Shopping completed! Purchased items added to Food Inventory."
                        st.rerun()

# TAB 3: Food inventory and expiration warnings
if page == "Food Inventory":
    st.header("Know what you already have")
    st.caption("Track food stocks and check expiration dates before your next shopping trip.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Unique products", len({(item["Product"], item["Size"]) for item in inventory}))
    c2.metric("Packages in stock", sum(item["Quantity"] for item in inventory))
    c3.metric("Expiring soon (batches)", expiring_soon)
    if not inventory:
        st.info("Your inventory is empty. Complete a shopping trip to add your purchases.")
    else:
        # Show earliest recorded expiration dates first
        ordered_items = sorted(enumerate(inventory), key=lambda pair: (
            days_until_expiration(pair[1]["Expiration Date"]) is None,
            days_until_expiration(pair[1]["Expiration Date"]) or 0))
        for i, item in ordered_items:
            with st.container(border=True):
                col1, col2, col3, col4 = st.columns([4, 2, 1, 1])
                col1.write(f"**{item['Product']} ({item['Size']})**")
                col1.caption(f"Purchased: {item['Purchase Date']}")
                col2.write(f"**{item['Quantity']} package(s)**")
                days_left = days_until_expiration(item["Expiration Date"])
                if days_left is None:
                    col1.caption("Expiration date not recorded")
                elif days_left < 0:
                    col1.error(f"Past recorded expiration by {abs(days_left)} day(s)")
                elif days_left <= 3:
                    col1.warning("Expires today" if days_left == 0 else f"Expires in {days_left} day(s)")
                else:
                    col1.caption(f"Expires in {days_left} days · {item['Expiration Date']}")
                if col3.button("Use 1", key=f"consume_{i}"):
                    # This copies the inventory records to avoid modifying the original data before saving succeeds.
                    updated = [entry.copy() for entry in inventory]
                    updated[i]["Quantity"] -= 1
                    if updated[i]["Quantity"] == 0:
                        updated.pop(i)
                    if save_inventory(updated):
                        st.rerun()
                if col4.button("Remove", key=f"inventory_remove_{i}"):
                    updated = [entry.copy() for j, entry in enumerate(inventory) if j != i]
                    if save_inventory(updated):
                        st.rerun()
        st.caption("Expiration dates do not guarantee food safety. Please check labels and storage conditions :)")
    st.caption("Inventory changes are automatically saved to inventory.csv.")

st.divider()
st.caption("SmartCart · Python / Streamlit / Pandas / Matplotlib · Manually recorded grocery prices and estimated transportation costs.")
