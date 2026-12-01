"""Step 2 - the question catalog: the ONLY answers the chat can give.

Each entry is one question a non-technical person might ask. It holds:
  id        short unique name
  title     the question as shown on suggestion chips
  page      page name shown to the user       page_file  path used for the "Open page" link
  section   where on that page the evidence is
  scope     which data the numbers cover
  questions several ways people might ask it (this is what the matcher searches)
  answer    plain-English text with {fact_key:format} placeholders filled from chat_facts.json
  requires  fact keys that must exist, otherwise the entry is switched off (never half-answered)
  caveat    one honest limitation line
  image     optional saved chart from outputs/

To add a question: add an entry here. No other file needs to change.
When you add a new page, add its entries here and its facts in chat/facts.py.
"""

SC_PAGE = ("Page default view: delivered orders, full date range. "
           "If you change the filters on the page, its numbers will differ from this answer.")
SC_FULL = "Full dataset (about two years, 2016-2018). Fixed: sidebar filters do not apply."

P_DEL = dict(page="Delivery Investigation", page_file="pages/1_Delivery_Investigation.py")
P_ROOT = dict(page="Root Cause and Fixes", page_file="pages/1_Root_Cause_and_Fixes.py")
P_REP = dict(page="Repeat Purchase", page_file="pages/2_Repeat_Purchase.py")
P_LOW = dict(page="Low-Review Drivers", page_file="pages/3_Low_Review_Drivers.py")
P_FRE = dict(page="Freight Impact", page_file="pages/4_Freight_Impact.py")
P_SEL = dict(page="Seller Performance", page_file="pages/5_Seller_Performance.py")

CATALOG = [
    # ------------------------------------------------------------ delivery
    dict(id="late_rate", title="How many orders arrive late?", **P_DEL, section="Top KPI row", scope=SC_PAGE,
         questions=["How many orders arrive late?", "What is the late delivery rate?",
                    "What percentage of deliveries are delayed?", "How often are orders late?",
                    "Are deliveries on time?", "How bad is our late delivery problem?",
                    "What share of orders miss the delivery date?", "How many orders are delivered after the estimated date?"],
         answer="Out of {del_orders:,.0f} delivered orders, **{del_late_rate:.1f}%** arrived after the date "
                "promised to the customer. On average an order took {del_avg_days:.1f} days to arrive.",
         requires=["del_orders", "del_late_rate", "del_avg_days"],
         caveat="'Late' means later than the estimated delivery date shown at purchase."),

    dict(id="late_hurts_reviews", title="Does late delivery hurt customer reviews?", **P_ROOT,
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

    dict(id="delay_dose", title="Does a longer delay hurt reviews more?", **P_ROOT,
         section="Is lateness really the reason customers are unhappy? (delay-size chart)", scope=SC_FULL,
         questions=["Does a longer delay make reviews worse?", "Does lateness have to be big to matter?",
                    "How many days late before customers get upset?", "Review drop by number of days late",
                    "Is a one day delay a problem?", "How does the damage grow with delay?"],
         answer="The damage grows with the delay: about **{dose_1_3:.1f} stars** lower at 1-3 days late, "
                "**{dose_4_7:.1f}** at 4-7 days, **{dose_8_14:.1f}** at 8-14 days and **{dose_15p:.1f}** at 15+ days.",
         requires=["dose_1_3", "dose_4_7", "dose_8_14", "dose_15p"],
         caveat="Same adjusted comparison as the main estimate; delay length is deliberately not adjusted for.",
         image="outputs/causal_delay_dose_response.png"),

    dict(id="reviews_late_vs_ontime", title="How do late and on-time orders compare on reviews?", **P_DEL,
         section="2 - Connect delivery outcomes to customer experience", scope=SC_PAGE,
         questions=["Average review for late vs on-time orders", "How do late orders compare with on-time orders?",
                    "What is the review score of late deliveries?", "Do on-time orders get better ratings?",
                    "Compare reviews of late and on-time deliveries"],
         answer="On-time orders average **{del_review_ontime:.2f}/5** while late orders average "
                "**{del_review_late:.2f}/5**, a gap of {del_review_gap:.2f} stars. "
                "{del_low_late:.0f}% of late orders get a 1-2 star review versus {del_low_ontime:.0f}% of on-time ones.",
         requires=["del_review_ontime", "del_review_late", "del_review_gap", "del_low_late", "del_low_ontime"],
         caveat="This is a filtered descriptive comparison, not a causal estimate. For the adjusted effect see the Root Cause page."),

    dict(id="late_causes", title="Why are deliveries late?", **P_ROOT, section="Where do late deliveries come from?",
         scope=SC_FULL,
         questions=["Why are deliveries late?", "What causes late deliveries?", "What is behind the delays?",
                    "Where do late deliveries come from?", "What are the reasons for late orders?",
                    "Root cause of late delivery", "What is making orders arrive late?"],
         answer="Four things stand out: **(1) sellers handing the parcel to the carrier after their deadline** "
                "({hl_share_of_late:.0f}% of all late orders), **(2) delivery promises that are too tight**, "
                "**(3) a few regions** ({del_top_states}) and **(4) peak months** ({del_peak_months}).",
         requires=["hl_share_of_late", "del_top_states", "del_peak_months"],
         caveat="Regions and months come from the Delivery page view; the handover share is from the full dataset."),

    dict(id="seller_handover", title="Does a seller's late handover cause late delivery?", **P_ROOT,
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

    dict(id="promise_tight", title="Are our delivery promises too tight?", **P_ROOT,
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

    dict(id="late_regions", title="Which states have the most late deliveries?", **P_DEL,
         section="1 - Locate the problem (states chart)", scope=SC_PAGE,
         questions=["Which states have the most late deliveries?", "Which regions are worst for delays?",
                    "Where are deliveries late most often?", "Which customer states have the highest late rate?",
                    "Which areas have delivery problems?", "Geography of late orders"],
         answer="The highest late rates (states with at least 20 orders) are: **{del_top_states}**.",
         requires=["del_top_states"],
         caveat="State is a broad geography proxy; it does not identify carrier-level causes."),

    dict(id="late_months", title="Which months have the most late deliveries?", **P_DEL,
         section="1 - Locate the problem (monthly line)", scope=SC_PAGE,
         questions=["Which months have the most late deliveries?", "Are there peak periods for delays?",
                    "When are deliveries most often late?", "Is late delivery seasonal?",
                    "Which months were worst for delivery?", "Late rate over time"],
         answer="Months that were late at least 1.5x as often as average (months with 300+ orders): "
                "**{del_peak_months}**.",
         requires=["del_peak_months"],
         caveat="Only about two years of data, so a one-off event cannot be told apart from a repeating season."),

    dict(id="route_type", title="Are cross-state shipments later?", **P_DEL,
         section="3 - Investigate operational drivers", scope=SC_PAGE,
         questions=["Are cross-state orders more often late?", "Does shipping to another state cause delays?",
                    "Same state vs different state delivery", "Does distance affect lateness?",
                    "Late rate by shipping route"],
         answer="Cross-state shipments are late **{route_cross_late:.1f}%** of the time versus "
                "**{route_same_late:.1f}%** when seller and customer are in the same state.",
         requires=["route_cross_late", "route_same_late"],
         caveat="Route type is a broad geography proxy; it does not identify carrier-level causes."),

    dict(id="what_to_do", title="What should we do about late deliveries?", **P_ROOT,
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
    dict(id="predict_late", title="Can we predict which orders will be late?", **P_ROOT,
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

    dict(id="model_drivers", title="What makes an order likely to be late?", page="Saved SHAP results (outputs/)",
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
    dict(id="repeat_rate", title="How many customers come back?", **P_REP, section="KPI row", scope=SC_PAGE,
         questions=["How many customers come back?", "What is the repeat customer rate?",
                    "Do customers buy again?", "What share of customers are repeat buyers?", "What proportion of customers order more than once?",
                    "How loyal are our customers?", "Customer retention rate"],
         answer="**{rep_rate:.1f}%** of customers ({rep_repeaters:,.0f} of {rep_customers:,.0f}) placed more than one order. "
                "Repeat customers account for {rep_order_share:.1f}% of orders, and the average customer placed "
                "{rep_avg_orders:.2f} orders.",
         requires=["rep_rate", "rep_repeaters", "rep_customers", "rep_order_share", "rep_avg_orders"],
         caveat="A customer with one order in the window may have bought before or after it."),

    dict(id="repeat_value", title="Are repeat customers worth more?", **P_REP, section="Repeat customers: value comparison",
         scope=SC_PAGE,
         questions=["Are repeat customers worth more?", "How much do repeat buyers spend?",
                    "Revenue per repeat customer vs one-time", "Is it worth keeping customers?",
                    "Value of repeat customers"],
         answer="A repeat customer brings in about **R$ {rep_rev_repeat:,.0f}** on average versus "
                "**R$ {rep_rev_once:,.0f}** for a one-time customer.",
         requires=["rep_rev_repeat", "rep_rev_once"],
         caveat="Repeat customers have placed more orders, so this partly reflects having had more chances to buy."),

    # ------------------------------------------------------------ reviews
    dict(id="low_review_rate", title="How many customers leave bad reviews?", **P_LOW, section="KPI row", scope=SC_PAGE,
         questions=["How many customers leave bad reviews?", "What percentage of reviews are 1 or 2 stars?",
                    "What is the low review rate?", "How satisfied are customers?",
                    "What is the average review score?", "How many unhappy customers do we have?"],
         answer="Among {low_reviewed:,.0f} reviewed orders, **{low_rate:.1f}%** ({low_count:,.0f}) are 1-2 star reviews. "
                "The average review is {low_avg:.2f}/5.",
         requires=["low_reviewed", "low_rate", "low_count", "low_avg"],
         caveat="Only orders with a review are counted."),

    dict(id="low_review_drivers", title="What is linked to low reviews?", **P_LOW,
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
    dict(id="freight_burden", title="How big is shipping cost compared with item value?", **P_FRE, section="KPI row",
         scope=SC_PAGE,
         questions=["How big is shipping cost compared with item value?", "What is the freight share?",
                    "How much do we spend on freight?", "What is the average freight per order?",
                    "Is shipping expensive for customers?", "Freight cost burden", "How much of the order value is freight?"],
         answer="Total freight is **R$ {fr_total:,.0f}** across {fr_orders:,.0f} orders, about R$ {fr_avg:,.2f} per order. "
                "The typical (median) order pays **{fr_median_share:.1f}%** of its item value in freight.",
         requires=["fr_total", "fr_orders", "fr_avg", "fr_median_share"],
         caveat="Freight share is a cost-burden indicator, not a measure of carrier efficiency or profitability."),

    dict(id="freight_where", title="Where is the freight burden highest?", **P_FRE,
         section="Where is freight burden highest?", scope=SC_PAGE,
         questions=["Where is freight highest?", "Which categories have the highest shipping cost?",
                    "Which states pay the most for shipping?", "Which products are expensive to ship?",
                    "Freight by category and state"],
         answer="By product category, freight is the largest share of item value for: **{fr_top_categories}**. "
                "By customer state, the highest average share is in: **{fr_top_states}**.",
         requires=["fr_top_categories", "fr_top_states"],
         caveat="A high share can reflect distance, item size or weight, basket value or geography."),

    dict(id="freight_reviews", title="Does a high shipping cost hurt reviews?", **P_FRE,
         section="Freight burden and review scores", scope=SC_PAGE,
         questions=["Does high freight hurt reviews?", "Do customers rate worse when shipping is expensive?",
                    "Freight and review scores", "Is expensive shipping linked to bad reviews?"],
         answer="Average review is **{fr_rev_low_band:.2f}/5** where freight is {fr_rev_low_label} of item value, "
                "versus **{fr_rev_high_band:.2f}/5** where it is {fr_rev_high_label}.",
         requires=["fr_rev_low_band", "fr_rev_low_label", "fr_rev_high_band", "fr_rev_high_label"],
         caveat="Do not read this as causal: freight share also reflects distance and order value."),

    # ------------------------------------------------------------ sellers
    dict(id="seller_overview", title="How are our sellers performing?", **P_SEL, section="KPI row and scorecard",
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
    dict(id="limitations", title="How much can we trust these results?", **P_ROOT,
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

    dict(id="about_data", title="What data is this based on?", page="README", page_file=None, section="Data",
         scope=SC_FULL,
         questions=["What data is this based on?", "Where does the data come from?", "What dataset is used?",
                    "How many orders are there?", "What period does the data cover?", "What is Olist?"],
         answer="The public **Olist Brazilian e-commerce dataset**: about 96,000 delivered orders from 2016-2018, "
                "joined from nine tables (orders, items, customers, sellers, products, payments, reviews and more).",
         requires=[], caveat="The data is historical and from one marketplace."),
]
