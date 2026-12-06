"""Step 2 - the question catalog: the ONLY answers the chat can give.

Each entry is one question a non-technical person might ask. It holds:
  id        short unique name
  title     the question as shown on the buttons
  topics    where the question appears in the menu: [(topic, sub-heading), ...]. The first one is its main topic.
  page      page name shown to the user       page_file  path used for the "Open page" link
  section   where on that page the evidence is
  scope     which data the numbers cover
  questions several ways people might ask it (this is what the typed-question matcher searches)
  answer    plain-English text with {fact_key:format} placeholders filled from chat_facts.json
  requires  fact keys that must exist, otherwise the entry is switched off (never half-answered)
  caveat    one honest limitation line
  image     optional saved chart from outputs/

To add a question: add an entry here (and its numbers in chat/facts.py). No other file needs to change.
To move a question to another topic: change its `topics`.
"""

# The menu the user sees first (same order as the buttons). Add or rename topics here.
TOPICS = [
    dict(name="Products", icon="🛍️", blurb="what sells, what costs most to ship and how products are rated"),
    dict(name="Sellers", icon="🏪", blurb="who sells the most and how sellers perform"),
    dict(name="Customers", icon="👥", blurb="who buys, how much they spend, where, when and how they pay"),
    dict(name="Delivery", icon="🚚", blurb="how fast orders arrive, why some are late and what to do about it"),
    dict(name="Reviews", icon="⭐", blurb="how happy customers are and what affects their ratings"),
    dict(name="About the data", icon="ℹ️", blurb="where the numbers come from and how far to trust them"),
]

SC_PAGE = ("Page default view: delivered orders, full date range. "
           "If you change the filters on the page, its numbers will differ from this answer.")
SC_FULL = "Full dataset (about two years, 2016-2018). Fixed: sidebar filters do not apply."

P_DASH = dict(page="Dashboard", page_file="app.py")
P_DEL = dict(page="Delivery Investigation", page_file="pages/1_Delivery_Investigation.py")
P_ROOT = dict(page="Root Cause and Fixes", page_file="pages/1_Root_Cause_and_Fixes.py")
P_REP = dict(page="Repeat Purchase", page_file="pages/2_Repeat_Purchase.py")
P_LOW = dict(page="Low-Review Drivers", page_file="pages/3_Low_Review_Drivers.py")
P_FRE = dict(page="Freight Impact", page_file="pages/4_Freight_Impact.py")
P_SEL = dict(page="Seller Performance", page_file="pages/5_Seller_Performance.py")

CATALOG = [
    # ------------------------------------------------------------ delivery
    dict(id="late_rate", topics=[('Delivery', 'How are deliveries doing?')], title="How many orders arrive late?", **P_DEL, section="Top KPI row", scope=SC_PAGE,
         questions=["How many orders arrive late?", "What is the late delivery rate?",
                    "What percentage of deliveries are delayed?", "How often are orders late?",
                    "Are deliveries on time?", "How bad is our late delivery problem?",
                    "What share of orders miss the delivery date?", "How many orders are delivered after the estimated date?", "What fraction of orders arrive after the promised delivery date?", "How often is the promised delivery date missed?"],
         answer="Out of {del_orders:,.0f} delivered orders, **{del_late_rate:.1f}%** arrived after the date "
                "promised to the customer. On average an order took {del_avg_days:.1f} days to arrive.",
         requires=["del_orders", "del_late_rate", "del_avg_days"],
         caveat="'Late' means later than the estimated delivery date shown at purchase."),

    dict(id="late_hurts_reviews", topics=[('Reviews', 'What affects ratings?'), ('Delivery', 'Effect on reviews')], title="Does late delivery hurt customer reviews?", **P_ROOT,
         section="Is lateness really the reason customers are unhappy?", scope=SC_FULL,
         questions=["Does late delivery hurt reviews?", "Do late orders get worse ratings?",
                    "Is lateness the reason customers are unhappy?", "How much do late deliveries lower review scores?",
                    "What is the effect of delay on customer satisfaction?",
                    "Do customers give bad reviews when orders are late?",
                    "Is it really lateness or are late orders just different?"],
         answer="Yes. A late delivery lowers the review by about **{causal_stars_adj:.1f} stars**, and raises the chance "
                "of a 1-2 star review by roughly **{causal_low_pp:.0f} percentage points**. This is after comparing "
                "like with like (same distance, product type, state, season and so on), so it is not just that late "
                "orders are different. The raw comparison gives almost the same answer "
                "({causal_stars_naive:.1f} stars).",
         requires=["causal_stars_adj", "causal_low_pp", "causal_stars_naive"],
         caveat="Strong evidence, not proof: unmeasured things such as damaged items or carrier problems could still play a part.",
         image="outputs/causal_delay_dose_response.png"),

    dict(id="delay_dose", topics=[('Reviews', 'What affects ratings?'), ('Delivery', 'Effect on reviews')], title="Does a longer delay hurt reviews more?", **P_ROOT,
         section="Is lateness really the reason customers are unhappy? (delay-size chart)", scope=SC_FULL,
         questions=["Does a longer delay make reviews worse?", "Does lateness have to be big to matter?",
                    "How many days late before customers get upset?", "Review drop by number of days late",
                    "Is a one day delay a problem?", "How does the damage grow with delay?"],
         answer="The damage grows with the delay: about **{dose_1_3:.1f} stars** lower at 1-3 days late, "
                "**{dose_4_7:.1f}** at 4-7 days, **{dose_8_14:.1f}** at 8-14 days and **{dose_15p:.1f}** at 15+ days.",
         requires=["dose_1_3", "dose_4_7", "dose_8_14", "dose_15p"],
         caveat="Same adjusted comparison as the main estimate; delay length is deliberately not adjusted for.",
         image="outputs/causal_delay_dose_response.png"),

    dict(id="reviews_late_vs_ontime", topics=[('Reviews', 'What affects ratings?')], title="How do late and on-time orders compare on reviews?", **P_DEL,
         section="2 - Connect delivery outcomes to customer experience", scope=SC_PAGE,
         questions=["Average review for late vs on-time orders", "How do late orders compare with on-time orders?",
                    "What is the review score of late deliveries?", "Do on-time orders get better ratings?",
                    "Compare reviews of late and on-time deliveries"],
         answer="On-time orders average **{del_review_ontime:.2f}/5** while late orders average "
                "**{del_review_late:.2f}/5**, a gap of {del_review_gap:.2f} stars. "
                "{del_low_late:.0f}% of late orders get a 1-2 star review versus {del_low_ontime:.0f}% of on-time ones.",
         requires=["del_review_ontime", "del_review_late", "del_review_gap", "del_low_late", "del_low_ontime"],
         caveat="This is a filtered descriptive comparison, not a causal estimate. For the adjusted effect see the Root Cause page."),

    dict(id="late_causes", topics=[('Delivery', 'Why are orders late?')], title="Why are deliveries late?", **P_ROOT, section="Where do late deliveries come from?",
         scope=SC_FULL,
         questions=["Why are deliveries late?", "What causes late deliveries?", "What is behind the delays?",
                    "Where do late deliveries come from?", "What are the reasons for late orders?",
                    "Root cause of late delivery", "What is making orders arrive late?"],
         answer="Four things stand out: **(1) sellers handing the parcel to the carrier after their deadline** "
                "({hl_share_of_late:.0f}% of all late orders), **(2) delivery promises that are too tight**, "
                "**(3) a few regions** ({del_top_states}) and **(4) peak months** ({del_peak_months}).",
         requires=["hl_share_of_late", "del_top_states", "del_peak_months"],
         caveat="Regions and months come from the Delivery page view; the handover share is from the full dataset."),

    dict(id="seller_handover", topics=[('Sellers', 'How do sellers perform?'), ('Delivery', 'Why are orders late?')], title="Does a seller's late handover cause late delivery?", **P_ROOT,
         section="1. Sellers handing over to the carrier late", scope=SC_FULL,
         questions=["Do sellers cause late deliveries?", "What happens when sellers ship late?",
                    "Seller handover to carrier after deadline", "Do late handovers lead to late delivery?",
                    "How much do seller delays matter?", "Are sellers missing their shipping deadlines?"],
         answer="Orders the seller hands to the carrier after the seller's own deadline arrive late "
                "**{hl_rate_late:.0f}%** of the time, versus **{hl_rate_ok:.1f}%** when handed over on time "
                "(about {hl_ratio:.1f}x as likely). These {hl_orders:,.0f} orders are {hl_share_of_orders:.0f}% of the total "
                "but account for {hl_share_of_late:.0f}% of all late deliveries.",
         requires=["hl_rate_late", "hl_rate_ok", "hl_ratio", "hl_orders", "hl_share_of_orders", "hl_share_of_late"],
         caveat="The gap holds after comparing like with like, but carrier-level data is not in the dataset."),

    dict(id="promise_tight", topics=[('Delivery', 'Why are orders late?')], title="Are our delivery promises too tight?", **P_ROOT,
         section="2. Delivery promises that are too tight", scope=SC_FULL,
         questions=["Are delivery promises too short?", "Is the estimated delivery date unrealistic?",
                    "Do shorter promised windows get missed more?", "How many late orders were only a few days late?",
                    "Should we add a buffer to the delivery date?", "Promised days and late deliveries"],
         answer="The shorter the promised window, the more often it is missed: **{promise_short_rate:.0f}%** of orders "
                "promised in 15 days or less arrive late, versus {promise_long_rate:.0f}% for 31-40 days. "
                "Also, **{promise_small_share:.0f}%** of late orders missed the promise by 3 days or less, "
                "so a modest buffer would have kept the promise.",
         requires=["promise_short_rate", "promise_long_rate", "promise_small_share"],
         caveat="A longer promise does not make delivery faster and could reduce sales. Test on a few routes first."),

    dict(id="late_regions", topics=[('Delivery', 'How are deliveries doing?')], title="Which states have the most late deliveries?", **P_DEL,
         section="1 - Locate the problem (states chart)", scope=SC_PAGE,
         questions=["Which states have the most late deliveries?", "Which regions are worst for delays?",
                    "Where are deliveries late most often?", "Which customer states have the highest late rate?",
                    "Which areas have delivery problems?", "Geography of late orders"],
         answer="The highest late rates (states with at least 20 orders) are: **{del_top_states}**.",
         requires=["del_top_states"],
         caveat="State is a broad geography proxy; it does not identify carrier-level causes."),

    dict(id="late_months", topics=[('Delivery', 'How are deliveries doing?')], title="Which months have the most late deliveries?", **P_DEL,
         section="1 - Locate the problem (monthly line)", scope=SC_PAGE,
         questions=["Which months have the most late deliveries?", "Are there peak periods for delays?",
                    "When are deliveries most often late?", "Is late delivery seasonal?",
                    "Which months were worst for delivery?", "Late rate over time"],
         answer="Months that were late at least 1.5x as often as average (months with 300+ orders): "
                "**{del_peak_months}**.",
         requires=["del_peak_months"],
         caveat="Only about two years of data, so a one-off event cannot be told apart from a repeating season."),

    dict(id="route_type", topics=[('Delivery', 'How are deliveries doing?')], title="Are cross-state shipments later?", **P_DEL,
         section="3 - Investigate operational drivers", scope=SC_PAGE,
         questions=["Are cross-state orders more often late?", "Does shipping to another state cause delays?",
                    "Same state vs different state delivery", "Does distance affect lateness?",
                    "Late rate by shipping route"],
         answer="Cross-state shipments are late **{route_cross_late:.1f}%** of the time versus "
                "**{route_same_late:.1f}%** when seller and customer are in the same state.",
         requires=["route_cross_late", "route_same_late"],
         caveat="Route type is a broad geography proxy; it does not identify carrier-level causes."),

    dict(id="what_to_do", topics=[('Delivery', 'Fixes and early warning')], title="What should we do about late deliveries?", **P_ROOT,
         section="What should we do about it?", scope=SC_FULL,
         questions=["What should we do about late deliveries?", "How do we fix late deliveries?",
                    "What actions can reduce delays?", "Recommendations to improve delivery",
                    "What is the plan to improve reviews?", "What are the fixes?", "What can we do to get better reviews?"],
         answer="The page proposes four actions, each aimed at a different cause: **(1) make seller handover deadlines "
                "stick** (high confidence: late handovers are linked to {hl_ratio:.1f}x more late deliveries), "
                "**(2) give promise dates customers can trust** (medium), **(3) fix the worst regions** (medium) and "
                "**(4) prepare for peak periods** (lower confidence). A risk model can also work as a daily watchlist. "
                "Use the slider on the page to see what happens if a fix only partly works.",
         requires=["hl_ratio"],
         caveat="The impact figures are scenarios; the actions overlap, so the numbers should not be added together."),

    # ------------------------------------------------------------ prediction
    dict(id="predict_late", topics=[('Delivery', 'Fixes and early warning')], title="Can we predict which orders will be late?", **P_ROOT,
         section="5. Early warning", scope=SC_FULL,
         questions=["Can we predict late deliveries?", "How accurate is the model?",
                    "Can we spot risky orders before they go wrong?", "How good is the prediction model?",
                    "Can we warn customers in advance?", "Does the machine learning model work?"],
         answer="Moderately. The model ranks orders by late risk. Checking only the riskiest 20% of orders would catch "
                "about **{lift20:.0f}%** of the late ones (the riskiest 10% catch {lift10:.0f}%), but only about "
                "{ml_precision:.0f}% of flagged orders are truly late, so use it as a daily watchlist, not an automatic "
                "decision. Its score is {ml_auc_random:.2f} on a random split (ROC-AUC, where 0.5 is guessing) but "
                "{ml_auc_time:.2f} on a time-based split, so it is weaker on future periods.",
         requires=["lift20", "lift10", "ml_precision", "ml_auc_random", "ml_auc_time"],
         caveat="Accuracy is deliberately not the headline metric: always guessing 'on time' scores about 92% while catching nothing."),

    dict(id="model_drivers", topics=[('Delivery', 'Fixes and early warning')], title="What makes an order likely to be late?", page="Saved SHAP results (outputs/)",
         page_file=None, section="SHAP plots in outputs/", scope=SC_FULL,
         questions=["What factors make an order late?", "Which features matter most to the model?",
                    "What does the model say drives lateness?", "Which factors push late risk up?",
                    "Explain the prediction model", "What are the most important features?"],
         answer="The model's most influential factors, in order, are: **{shap_top}**. Short promised windows, long "
                "distances, cross-state shipping and peak months push the late risk up.",
         requires=["shap_top"],
         caveat="These show what the model relies on, which is not the same as proof of cause.",
         image="outputs/shap_bar.png"),

    # ------------------------------------------------------------ repeat purchase
    dict(id="repeat_rate", topics=[('Customers', 'Who buys and how much?')], title="How many customers come back?", **P_REP, section="KPI row", scope=SC_PAGE,
         questions=["How many customers come back?", "What is the repeat customer rate?",
                    "Do customers buy again?", "What share of customers are repeat buyers?", "What proportion of customers order more than once?",
                    "How loyal are our customers?", "Customer retention rate"],
         answer="**{rep_rate:.1f}%** of customers ({rep_repeaters:,.0f} of {rep_customers:,.0f}) placed more than one order. "
                "Repeat customers account for {rep_order_share:.1f}% of orders, and the average customer placed "
                "{rep_avg_orders:.2f} orders.",
         requires=["rep_rate", "rep_repeaters", "rep_customers", "rep_order_share", "rep_avg_orders"],
         caveat="A customer with one order in the window may have bought before or after it."),

    dict(id="repeat_value", topics=[('Customers', 'Who buys and how much?')], title="Are repeat customers worth more?", **P_REP, section="Repeat customers: value comparison",
         scope=SC_PAGE,
         questions=["Are repeat customers worth more?", "How much do repeat buyers spend?",
                    "Revenue per repeat customer vs one-time", "Is it worth keeping customers?",
                    "Value of repeat customers"],
         answer="A repeat customer brings in about **R$ {rep_rev_repeat:,.0f}** on average versus "
                "**R$ {rep_rev_once:,.0f}** for a one-time customer.",
         requires=["rep_rev_repeat", "rep_rev_once"],
         caveat="Repeat customers have placed more orders, so this partly reflects having had more chances to buy."),

    # ------------------------------------------------------------ reviews
    dict(id="low_review_rate", topics=[('Reviews', 'How happy are customers?')], title="How many customers leave bad reviews?", **P_LOW, section="KPI row", scope=SC_PAGE,
         questions=["How many customers leave bad reviews?", "What percentage of reviews are 1 or 2 stars?",
                    "What is the low review rate?", "How satisfied are customers?",
                    "What is the average review score?", "How many unhappy customers do we have?"],
         answer="Among {low_reviewed:,.0f} reviewed orders, **{low_rate:.1f}%** ({low_count:,.0f}) are 1-2 star reviews. "
                "The average review is {low_avg:.2f}/5.",
         requires=["low_reviewed", "low_rate", "low_count", "low_avg"],
         caveat="Only orders with a review are counted."),

    dict(id="low_review_drivers", topics=[('Reviews', 'What affects ratings?'), ('Products', 'Ratings and shipping cost')], title="What is linked to low reviews?", **P_LOW,
         section="Compare low-review rates across potential drivers", scope=SC_PAGE,
         questions=["What is linked to low reviews?", "What drives bad reviews?", "Why do customers give 1 star?",
                    "Which product categories get the worst reviews?", "Which categories have the most unhappy customers?",
                    "What are the reasons for low ratings?"],
         answer="Late delivery is one clear link: {del_low_late:.0f}% of late orders get a 1-2 star review versus "
                "{del_low_ontime:.0f}% of on-time ones. By product category, the highest low-review rates are: "
                "**{low_top_categories}**. Orders where freight is {low_worst_band} of the item value have the highest "
                "low-review rate by freight band ({low_worst_band_rate:.0f}%).",
         requires=["del_low_late", "del_low_ontime", "low_top_categories", "low_worst_band", "low_worst_band_rate"],
         caveat="These are observational associations; reviews also reflect product quality, damage, expectations and service."),

    # ------------------------------------------------------------ freight
    dict(id="freight_burden", topics=[('Delivery', 'Shipping cost')], title="How big is shipping cost compared with item value?", **P_FRE, section="KPI row",
         scope=SC_PAGE,
         questions=["How big is shipping cost compared with item value?", "What is the freight share?",
                    "How much do we spend on freight?", "What is the average freight per order?",
                    "Is shipping expensive for customers?", "Freight cost burden", "How much of the order value is freight?", "How much of the product price goes on shipping?", "What portion of the item price is shipping cost?"],
         answer="Total freight is **R$ {fr_total:,.0f}** across {fr_orders:,.0f} orders, about R$ {fr_avg:,.2f} per order. "
                "The typical (median) order pays **{fr_median_share:.1f}%** of its item value in freight.",
         requires=["fr_total", "fr_orders", "fr_avg", "fr_median_share"],
         caveat="Freight share is a cost-burden indicator, not a measure of carrier efficiency or profitability."),

    dict(id="freight_where", topics=[('Products', 'Ratings and shipping cost'), ('Delivery', 'Shipping cost')], title="Where is the freight burden highest?", **P_FRE,
         section="Where is freight burden highest?", scope=SC_PAGE,
         questions=["Where is freight highest?", "Which categories have the highest shipping cost?",
                    "Which states pay the most for shipping?", "Which products are expensive to ship?",
                    "Freight by category and state"],
         answer="By product category, freight is the largest share of item value for: **{fr_top_categories}**. "
                "By customer state, the highest average share is in: **{fr_top_states}**.",
         requires=["fr_top_categories", "fr_top_states"],
         caveat="A high share can reflect distance, item size or weight, basket value or geography."),

    dict(id="freight_reviews", topics=[('Reviews', 'What affects ratings?')], title="Does a high shipping cost hurt reviews?", **P_FRE,
         section="Freight burden and review scores", scope=SC_PAGE,
         questions=["Does high freight hurt reviews?", "Do customers rate worse when shipping is expensive?",
                    "Freight and review scores", "Is expensive shipping linked to bad reviews?"],
         answer="Average review is **{fr_rev_low_band:.2f}/5** where freight is {fr_rev_low_label} of item value, "
                "versus **{fr_rev_high_band:.2f}/5** where it is {fr_rev_high_label}.",
         requires=["fr_rev_low_band", "fr_rev_low_label", "fr_rev_high_band", "fr_rev_high_label"],
         caveat="Do not read this as causal: freight share also reflects distance and order value."),

    # ------------------------------------------------------------ sellers
    dict(id="seller_overview", topics=[('Sellers', 'How do sellers perform?')], title="How are our sellers performing?", **P_SEL, section="KPI row and scorecard",
         scope=SC_PAGE,
         questions=["How are our sellers performing?", "Which sellers are the worst?",
                    "Which sellers have the highest late rate?", "Seller scorecard", "Who are the problem sellers?",
                    "How many sellers do we have?"],
         answer="{sel_qualified:,.0f} sellers have at least {sel_min:.0f} orders (of {sel_all:,.0f} in total). "
                "Together their late rate is **{sel_late_rate:.1f}%** and their average review is {sel_avg_review:.2f}/5. "
                "The highest late rates are: {sel_worst_late}. Open the page to adjust the minimum-orders slider and see the full table.",
         requires=["sel_qualified", "sel_min", "sel_all", "sel_late_rate", "sel_avg_review", "sel_worst_late"],
         caveat="Seller comparisons are descriptive; product mix, geography and sample size differ across sellers."),

    # ------------------------------------------------------------ trust
    dict(id="limitations", topics=[('About the data', 'Trust')], title="How much can we trust these results?", **P_ROOT,
         section="What this analysis can and cannot tell you", scope=SC_FULL,
         questions=["How much can we trust this?", "What are the limitations?", "Is this proof?",
                    "What can't this analysis tell us?", "How reliable are the results?",
                    "What are the caveats?", "Are these numbers certain?"],
         answer="The evidence is strong but not a guarantee. (1) We compared like with like on everything in the data, "
                "but damaged items, carrier problems or weather are not measured. (2) Only the review score is analysed, "
                "not the comment text. (3) There are only about two years of data, so seasonal patterns may be one-offs. "
                "(4) The impact numbers are scenarios that ignore side effects. (5) The risk model is a guide, not a judge. "
                "The best next step is to pilot one or two actions and measure whether late rates and reviews move.",
         requires=[], caveat="This summarises the limitations section of the page."),

    dict(id="about_data", topics=[('About the data', 'Data')], title="What data is this based on?", page="README", page_file=None, section="Data",
         scope=SC_FULL,
         questions=["What data is this based on?", "Where does the data come from?", "What dataset is used?",
                    "How many orders are there?", "What period does the data cover?", "What is Olist?"],
         answer="The public **Olist Brazilian e-commerce dataset**: about 96,000 delivered orders from 2016-2018, "
                "joined from nine tables (orders, items, customers, sellers, products, payments, reviews and more).",
         requires=[], caveat="The data is historical and from one marketplace."),

    # =========================================================================== added for the topic menu
    # ------------------------------------------------------------ customers (main dashboard)
    dict(id="dash_totals", topics=[("Customers", "Who buys and how much?")], title="How many orders and customers do we have?",
         **P_DASH, section="Top KPI rows", scope=SC_PAGE,
         questions=["How many orders and customers do we have?", "How many customers do we have?",
                    "What is the total revenue?", "How much have we sold?", "How many orders have been placed?",
                    "How big is the business?", "Total number of orders"],
         answer="We have **{dash_orders:,.0f} delivered orders** from **{dash_customers:,.0f} customers**, "
                "bringing in **{dash_revenue_fmt}** in item revenue (before shipping).",
         requires=["dash_orders", "dash_customers", "dash_revenue_fmt"],
         caveat="Revenue here is the value of the items only; freight is not included."),

    dict(id="dash_spend", topics=[("Customers", "Who buys and how much?")], title="How much does a customer spend?",
         **P_DASH, section="Top KPI rows (Avg Order Value, Revenue, Unique Customers)", scope=SC_PAGE,
         questions=["How much does a customer spend?", "What is the average revenue per customer?",
                    "What is the average order value?", "How much is a typical order worth?",
                    "Average spend per customer", "How much money does each customer bring in?",
                    "Revenue per customer", "Average basket size"],
         answer="A typical order is worth **R$ {dash_aov:,.2f}**. Across all customers, the average customer brings in "
                "**R$ {dash_rev_per_customer:,.2f}** (total item revenue of {dash_revenue_fmt} divided by "
                "{dash_customers:,.0f} customers).",
         requires=["dash_aov", "dash_rev_per_customer", "dash_revenue_fmt", "dash_customers"],
         caveat="Revenue per customer = total item revenue / unique customers, both shown on the dashboard. Freight is not included."),

    dict(id="top_states_revenue", topics=[("Customers", "Where and when?")], title="Which states bring in the most revenue?",
         **P_DASH, section="Customers & Geography tab (Revenue by Customer State)", scope=SC_PAGE,
         questions=["Which states bring in the most revenue?", "Where do most of our sales come from?",
                    "Which regions sell the most?", "Top states by revenue", "Which state has the most customers spending?",
                    "Biggest markets by state", "Which states generate the highest sales?", "Which states have the highest sales?"],
         answer="The states with the highest revenue are: **{dash_top_states_rev}**.",
         requires=["dash_top_states_rev"], caveat="Revenue is by customer state and counts item value only."),

    dict(id="top_cities_revenue", topics=[("Customers", "Where and when?")], title="Which cities bring in the most revenue?",
         **P_DASH, section="Customers & Geography tab (Top 10 Cities by Revenue)", scope=SC_PAGE,
         questions=["Which cities bring in the most revenue?", "Top cities by sales", "Which city buys the most?",
                    "Biggest cities for orders", "Where are our best cities?"],
         answer="The cities with the highest revenue are: **{dash_top_cities_rev}**.",
         requires=["dash_top_cities_rev"], caveat="Revenue is by customer city and counts item value only."),

    dict(id="when_buy", topics=[("Customers", "Where and when?")], title="When do customers buy?",
         **P_DASH, section="Customers & Geography tab (weekday x hour heatmap)", scope=SC_PAGE,
         questions=["When do customers buy?", "Which day of the week is busiest?", "What time of day do people order?",
                    "Busiest hour for orders", "Which day do we get the most orders?", "Peak shopping time",
                    "What is the best day to run a promotion?"],
         answer="Customers order most on **{buy_top_day}** ({buy_top_day_pct:.0f}% of orders) and least on "
                "{buy_low_day}. The busiest hour of the day is **{buy_top_hour}**.",
         requires=["buy_top_day", "buy_top_day_pct", "buy_low_day", "buy_top_hour"],
         caveat="Read from the weekday x hour heatmap, using the order times recorded in the data."),

    dict(id="revenue_trend", topics=[("Customers", "Where and when?")], title="Which month had the highest revenue?",
         **P_DASH, section="Overview tab (Monthly Revenue & Orders)", scope=SC_PAGE,
         questions=["Which month had the highest revenue?", "When were sales the highest?", "Best month for sales",
                    "What was our peak month?", "How are sales trending over time?", "Monthly revenue"],
         answer="Revenue peaked in **{rev_peak_month}** at **{rev_peak_fmt}** from {rev_peak_orders:,.0f} orders.",
         requires=["rev_peak_month", "rev_peak_fmt", "rev_peak_orders"],
         caveat="The data is sparse in late 2016 and after August 2018, so compare months within 2017-2018."),

    dict(id="payment_methods", topics=[("Customers", "How do they pay?")], title="How do customers pay?",
         **P_DASH, section="Overview tab (Payment Method Share)", scope=SC_PAGE,
         questions=["How do customers pay?", "What payment methods are used?", "Do people pay by credit card?",
                    "Which payment type is most popular?", "Payment method share", "What is the most common way to pay?"],
         answer="By value, customers pay mostly by: **{pay_top}**.",
         requires=["pay_top"], caveat="Shares are by payment value, using each order's main payment type."),

    dict(id="installments", topics=[("Customers", "How do they pay?")], title="Do customers pay in instalments?",
         **P_DASH, section="Overview tab (Installments per Order)", scope=SC_PAGE,
         questions=["Do customers pay in instalments?", "How many instalments do people choose?",
                    "Do customers pay in one go?", "What share of orders use instalments?", "Installments per order",
                    "Do people split payments?"],
         answer="**{inst_single_pct:.0f}%** of orders are paid in a single payment, and **{inst_6plus_pct:.0f}%** are "
                "spread over 6 or more instalments.",
         requires=["inst_single_pct", "inst_6plus_pct"], caveat="Uses the highest instalment count recorded for each order."),

    # ------------------------------------------------------------ products (main dashboard)
    dict(id="top_categories_revenue", topics=[("Products", "What sells?")], title="Which product categories earn the most?",
         **P_DASH, section="Products & Sellers tab (Top 10 Categories by Revenue)", scope=SC_PAGE,
         questions=["Which product categories earn the most?", "What are the best selling categories by revenue?",
                    "Which products make the most money?", "Top categories by revenue", "What sells best?",
                    "Which category brings the most sales?"],
         answer="The categories with the highest revenue are: **{prod_top_revenue}**.",
         requires=["prod_top_revenue"], caveat="Revenue counts item prices only, not shipping."),

    dict(id="top_categories_items", topics=[("Products", "What sells?")], title="Which categories sell the most items?",
         **P_DASH, section="Products & Sellers tab (Top 10 Categories by Items Sold)", scope=SC_PAGE,
         questions=["Which categories sell the most items?", "Most popular product categories", "What do customers buy most often?",
                    "Top categories by number of items sold", "Which products are bought the most?"],
         answer="The categories with the most items sold are: **{prod_top_items}**.",
         requires=["prod_top_items"], caveat="Most items sold is not the same as most revenue: cheap items sell in larger numbers."),

    dict(id="best_reviewed_categories", topics=[("Products", "Ratings and shipping cost")],
         title="Which product categories are rated best?", **P_DASH,
         section="Products & Sellers tab (Category Map: Price vs Satisfaction)", scope=SC_PAGE,
         questions=["Which product categories are rated best?", "Which products have the best reviews?",
                    "Which categories make customers happiest?", "Best reviewed categories", "Highest rated products"],
         answer="Among categories with at least 100 items sold, the best average reviews (out of 5) are: "
                "**{prod_best_reviewed}**.",
         requires=["prod_best_reviewed"], caveat="Only categories with 100+ items sold are compared, to avoid tiny samples."),

    # ------------------------------------------------------------ sellers
    dict(id="seller_top_revenue", topics=[("Sellers", "Who sells the most?")], title="Who are our biggest sellers?",
         **P_DASH, section="Products & Sellers tab (Top 10 Sellers by Revenue)", scope=SC_PAGE,
         questions=["Who are our biggest sellers?", "Which sellers earn the most?", "Top sellers by revenue",
                    "Who sells the most?", "Best performing sellers by sales", "Which seller brings in the most money?"],
         answer="The top sellers by revenue are: **{dash_top_sellers}**. The single biggest seller brings in "
                "{dash_top1_share:.1f}% of all revenue.",
         requires=["dash_top_sellers", "dash_top1_share"],
         caveat="Sellers are shown by the first 8 characters of their anonymised ID."),

    dict(id="seller_concentration", topics=[("Sellers", "Who sells the most?")],
         title="Do a few sellers make most of the revenue?", **P_DASH,
         section="Products & Sellers tab (Seller Concentration, Pareto curve)", scope=SC_PAGE,
         questions=["Do a few sellers make most of the revenue?", "How concentrated is seller revenue?",
                    "Do we depend on a few sellers?", "What share of revenue comes from the top sellers?",
                    "How many sellers do we have?", "Pareto of sellers"],
         answer="The top 20% of sellers generate **{dash_top20_share:.0f}%** of revenue, out of "
                "{dash_active_sellers:,.0f} active sellers.",
         requires=["dash_top20_share", "dash_active_sellers"], caveat="Counts sellers with at least one delivered order."),

    dict(id="seller_few_or_many", topics=[("Sellers", "How do sellers perform?")],
         title="Is late shipping a few bad sellers or most sellers?", **P_ROOT, section="Sellers to start with",
         scope=SC_FULL,
         questions=["Is late shipping a few bad sellers or most sellers?", "Should we remove a few bad sellers?",
                    "Are late handovers concentrated in a few sellers?", "Is it just a handful of sellers?",
                    "Should we blacklist sellers?", "How widespread are late handovers across sellers?"],
         answer="It is widespread. The 10 sellers with the most late handovers (among sellers with 50+ orders) cause only "
                "**{hl_top10_share:.0f}%** of all late handovers, so a rule that applies to every seller matters more "
                "than a short blacklist.",
         requires=["hl_top10_share"], caveat="Handover means the seller giving the parcel to the carrier after their own deadline."),

    # ------------------------------------------------------------ delivery
    dict(id="delivery_time", topics=[("Delivery", "How are deliveries doing?")], title="How long does delivery take?",
         **P_DASH, section="Top KPI rows and Delivery & Reviews tab", scope=SC_PAGE,
         questions=["How long does delivery take?", "What is the average delivery time?", "How many days until an order arrives?",
                    "Do orders arrive earlier than promised?", "Actual vs estimated delivery time",
                    "Is delivery slower between states?", "How fast do we deliver?"],
         answer="On average an order takes **{dash_avg_days:.1f} days** to arrive, while customers are promised "
                "**{dash_est_days:.1f} days**, so the promise is about {dash_buffer_days:.0f} days longer than the real "
                "time. Orders within the same state take {dash_route_same_days:.1f} days and orders across states take "
                "{dash_route_cross_days:.1f} days.",
         requires=["dash_avg_days", "dash_est_days", "dash_buffer_days", "dash_route_same_days", "dash_route_cross_days"],
         caveat="The average hides late orders: see the late-delivery questions for how often the promise is missed."),

    dict(id="order_status", topics=[("Delivery", "How are deliveries doing?")], title="How many orders are cancelled or not delivered?",
         **P_DASH, section="Overview tab (Order Status)", scope="All order statuses, full date range (this chart ignores the status filter).",
         questions=["How many orders are cancelled or not delivered?", "What is the cancellation rate?",
                    "What share of orders are delivered?", "How many orders get cancelled?", "Order status breakdown",
                    "Do some orders never arrive?"],
         answer="**{status_delivered_pct:.1f}%** of all orders were delivered and **{status_canceled_pct:.1f}%** were "
                "cancelled. The rest are in other statuses such as shipped, processing or unavailable.",
         requires=["status_delivered_pct", "status_canceled_pct"], caveat="Counts every order in the data, whatever its status."),

    # ------------------------------------------------------------ reviews
    dict(id="review_distribution", topics=[("Reviews", "How happy are customers?")], title="How many customers give 5 stars?",
         **P_DASH, section="Delivery & Reviews tab (Review Score Distribution)", scope=SC_PAGE,
         questions=["How many customers give 5 stars?", "What is the review score distribution?",
                    "Are customers happy?", "How are reviews spread across stars?", "What share of reviews are positive?",
                    "How many 1 star reviews?", "What percentage of customers give top marks?", "How many reviews are 5 stars?"],
         answer="Most customers are happy: **{rev_5_pct:.0f}%** of reviews are 5 stars and {rev_4_pct:.0f}% are 4 stars. "
                "Only {rev_1_pct:.0f}% are 1 star.",
         requires=["rev_5_pct", "rev_4_pct", "rev_1_pct"], caveat="Only orders that left a review are counted."),

    dict(id="reviews_by_delay", topics=[("Reviews", "What affects ratings?"), ("Delivery", "Effect on reviews")],
         title="What review score do orders get by how late they are?", **P_DASH,
         section="Delivery & Reviews tab (Avg Review Score by Delivery Delay)", scope=SC_PAGE,
         questions=["What review score do orders get by how late they are?", "Average review by days late",
                    "How do reviews change with delivery delay?", "What rating do early orders get?",
                    "Review score for very late orders", "Reviews for on time vs a week late", "How do ratings drop as orders get later?", "How much do reviews fall when orders arrive later?"],
         answer="Orders that arrive on time or early average **{bk_ontime:.2f}/5**. This drops to **{bk_late13:.2f}** "
                "when 1-3 days late, **{bk_late47:.2f}** when 4-7 days late and **{bk_late7p:.2f}** when more than a week late.",
         requires=["bk_ontime", "bk_late13", "bk_late47", "bk_late7p"],
         caveat="Descriptive averages, not a causal estimate. See 'Does late delivery hurt customer reviews?' for the adjusted effect."),
]
