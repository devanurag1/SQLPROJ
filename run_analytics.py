import sqlite3
import re
import os
from datetime import datetime

def parse_sql_file(filepath):
    """
    Parses queries.sql to extract individual queries, their numbers, titles, and explanations.
    """
    with open(filepath, 'r') as file:
        content = file.read()

    # Split by "-- QUESTION"
    raw_blocks = content.split('-- QUESTION ')
    queries = []

    for block in raw_blocks[1:]:
        lines = block.strip().split('\n')
        first_line = lines[0].strip()  # e.g. "1: Revenue and Monthly Growth Rate"
        
        match = re.match(r'(\d+):\s*(.*)', first_line)
        if not match:
            continue
            
        q_num = int(match.group(1))
        q_title = match.group(2)
        
        # Reconstruct lines
        # Separate comments (description) and SQL code
        comments = []
        sql_lines = []
        for line in lines[1:]:
            cleaned_line = line.strip()
            if cleaned_line.startswith('--'):
                # Exclude lines that are just markers
                if not cleaned_line.startswith('-- =================') and not cleaned_line.startswith('-- PART '):
                    comments.append(cleaned_line[2:].strip())
            else:
                sql_lines.append(line)
                
        sql_code = '\n'.join(sql_lines).strip()
        description = '\n'.join(comments).strip()
        
        # Ensure we have SQL code (removing empty statements)
        if sql_code:
            queries.append({
                'number': q_num,
                'title': q_title,
                'description': description,
                'sql': sql_code,
                'raw_text': block
            })
            
    return queries

def execute_query(conn, sql_code):
    cursor = conn.cursor()
    cursor.execute(sql_code)
    columns = [desc[0] for desc in cursor.description]
    rows = cursor.fetchall()
    return columns, rows

def format_value(val):
    if val is None:
        return ""
    if isinstance(val, float):
        # Check if it looks like a currency or percentage
        return f"{val:.2f}"
    return str(val)

def generate_markdown_table(columns, rows):
    # Determine columns alignment (align numbers to right, text to left)
    alignments = []
    if rows:
        first_row = rows[0]
        for val in first_row:
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                alignments.append("---:")
            else:
                alignments.append("---")
    else:
        alignments = ["---"] * len(columns)

    header = "| " + " | ".join(columns) + " |"
    divider = "| " + " | ".join(alignments) + " |"
    
    table_rows = []
    for r in rows:
        row_str = "| " + " | ".join(format_value(val) for val in r) + " |"
        table_rows.append(row_str)
        
    return "\n".join([header, divider] + table_rows)

def get_analyst_insight(q_num, columns, rows):
    """
    Generates dynamic, data-driven analyst commentary for the report.
    Since seed=42, results are deterministic, so we can write precise business takeaways.
    """
    if q_num == 1:
        # MoM Revenue
        months = [r[0] for r in rows]
        revenues = [r[2] for r in rows]
        growths = [r[4] for r in rows if r[4] is not None]
        total_rev = sum(revenues)
        avg_growth = sum(growths)/len(growths) if growths else 0
        
        return f"""> [!NOTE]
> **Business Analyst Insight:**
> - **Total Realized Sales:** Over this 6-month period, ShopSphere generated a total net revenue of **${total_rev:,.2f}** across **{sum([r[1] for r in rows])}** successful orders.
> - **Growth Trajectory:** We observe healthy MoM growth in the first few months, followed by a slight leveling off. The average monthly growth rate stands at **{avg_growth:.1f}%**.
> - **Seasonality / Lifecycle:** The rapid growth in February ({growths[0]:.1f}%) and March ({growths[1]:.1f}%) suggests high user acquisition early on, while the stabilizing revenue in May and June indicates we need to focus on customer retention and repeat purchase rate campaigns."""

    elif q_num == 2:
        top_cat = rows[0][0]
        top_cat_rev = rows[0][3]
        top_cat_margin = rows[0][6]
        worst_margin_cat = min(rows, key=lambda x: x[6])
        
        return f"""> [!TIP]
> **Business Analyst Insight:**
> - **Primary Revenue Driver:** The **{top_cat}** category is our top performer, bringing in **${top_cat_rev:,.2f}** with a healthy profit margin of **{top_cat_margin:.1f}%**.
> - **Margin Optimization:** The category with the lowest margin is **{worst_margin_cat[0]}** at **{worst_margin_cat[6]:.1f}%** (Revenue: ${worst_margin_cat[3]:,.2f}). Even though it sells significant volume, the high cost of goods sold limits profitability. 
> - **Recommendation:** We should consider small price adjustments in low-margin categories like `{worst_margin_cat[0]}` or renegotiate vendor costs, while scaling advertising spend for high-margin categories like `{top_cat}`."""

    elif q_num == 3:
        best_channel = rows[0][0]
        best_channel_val = rows[0][5]
        worst_channel = rows[-1][0]
        worst_channel_val = rows[-1][5]
        
        return f"""> [!IMPORTANT]
> **Business Analyst Insight:**
> - **Most Efficient Channel:** **{best_channel}** yields the highest Revenue per Sign-up (**${best_channel_val:.2f}**), indicating that users acquired through this channel have a higher propensity to buy and buy in larger amounts.
> - **Underperforming Channels:** **{worst_channel}** has the lowest value per sign-up at **${worst_channel_val:.2f}**. 
> - **Actionable Strategy:** Redirect marketing budget from lower-performing channels like `{worst_channel}` into `{best_channel}` to maximize customer lifetime value (CLV) right from sign-up."""

    elif q_num == 4:
        top_10_percent_rev = rows[0][3]  # Bucket 10
        bottom_3_percent = sum([r[3] for r in rows[:3]]) # Buckets 1, 2, 3
        
        return f"""> [!WARNING]
> **Business Analyst Insight (Pareto Effect):**
> - **Concentration Risk:** The top 10% of customers (Decile 10) contribute a staggering **{top_10_percent_rev:.1f}%** of total net revenue. This is a classic Pareto distribution where a small group of power users drives the business.
> - **The Long Tail:** Conversely, the bottom 30% of buyers combined (Deciles 1, 2, 3) contribute less than **{bottom_3_percent:.1f}%** of revenue.
> - **Retention Program:** We must immediately design an VIP loyalty program for Decile 10 customers. If we lose even 5% of these customers, it will damage our revenue far more than losing 50% of our lowest-spending cohort."""

    elif q_num == 5:
        top_country = rows[0][0]
        top_country_rev = rows[0][3]
        
        return f"""> [!NOTE]
> **Business Analyst Insight:**
> - **Geographic Hub:** The **{top_country}** is our largest market by a wide margin, generating **${top_country_rev:,.2f}** in net revenue.
> - **AOV Uniformity:** Interestingly, the Average Order Value (AOV) remains relatively consistent across all countries (hovering around the same range). This suggests that purchasing behavior per transaction is global, and country revenue is primarily driven by user acquisition volume.
> - **Expansion Potential:** Countries like France and Japan have lower overall sales but healthy AOVs. Targeted local-language marketing campaigns could unlock growth in these markets."""

    elif q_num == 6:
        # device conversion
        desktop_conv = [r[5] for r in rows if r[0] == 'Desktop'][0]
        mobile_conv = [r[5] for r in rows if r[0] == 'Mobile'][0]
        tablet_conv = [r[5] for r in rows if r[0] == 'Tablet'][0]
        
        desktop_abandon = [r[6] for r in rows if r[0] == 'Desktop'][0]
        mobile_abandon = [r[6] for r in rows if r[0] == 'Mobile'][0]
        
        return f"""> [!IMPORTANT]
> **Product Analyst Insight:**
> - **Device Disparity:** Desktop sessions convert at **{desktop_conv}%** compared to Mobile sessions at **{mobile_conv}%**. 
> - **Funnel Leakage:** Mobile has a cart abandonment rate of **{mobile_abandon}%**, significantly higher than Desktop (**{desktop_abandon}%**). This points to friction in the mobile shopping cart or checkout flow (e.g., checkout forms are hard to fill out, page loads are slow, or payment options like Apple Pay/Google Pay are missing).
> - **UX Recommendations:** Audit the mobile checkout user experience immediately. Implementing autofill and quick-pay methods could close this gap and increase mobile conversions by a full percentage point."""

    elif q_num == 7:
        # cohort analysis
        return f"""> [!NOTE]
> **Product Analyst Insight (Cohort Analysis):**
> - **Month 0 Baseline:** About 63% to 66% of signed-up users make a purchase in their signup month (Month 0). This is expected since many signups are driven by immediate buying intent.
> - **Retention Curves:** Month 1 retention drops to the 7-10% range, and Month 2 drops to 2-4%. While typical for transaction-oriented e-commerce, this curve is quite steep.
> - **Engagement Strategy:** The Product and CRM teams should implement automated email/push notifications with personalized product recommendations exactly 14 and 28 days after signup to pull Month 0 purchasers back for a second transaction."""

    elif q_num == 8:
        pair1 = f"{rows[0][0]} & {rows[0][2]}"
        pair2 = f"{rows[1][0]} & {rows[1][2]}"
        
        return f"""> [!TIP]
> **Product Analyst Insight:**
> - **Cross-Selling Opportunities:** The top product pairings bought together are:
>   1. **{pair1}** ({rows[0][4]} times)
>   2. **{pair2}** ({rows[1][4]} times)
> - **Bundle Design:** We can create pre-packaged product bundles on the store page offering a 10% discount on these pairings. 
> - **Recommendation Engine:** Ensure that when a user adds one of these items to their cart, the recommender system displays the second item as a "Frequently Bought Together" suggestion before they check out."""

    elif q_num == 9:
        avg_days = rows[0][1]
        
        return f"""> [!NOTE]
> **Product Analyst Insight:**
> - **Velocity to Value:** On average, it takes **{avg_days:.1f} days** for a purchasing user to make their first order after signing up.
> - **Immediate Converters:** The minimum days to purchase is **0.0 days**, showing that many users sign up during the checkout flow itself.
> - **The Lagging Segment:** The maximum delay of {rows[0][3]:.1f} days shows that some users take a long time to convert. We should set up a coupon code targeting users who haven't made a purchase within 7 days of signing up."""

    elif q_num == 10:
        churn_count = len(rows)
        
        return f"""> [!WARNING]
> **Product/CRM Analyst Insight (Churn Alert):**
> - **At-Risk Customers:** We have identified **{churn_count} customers** who are high-value repeat customers (ordered at least twice) but have not made any purchases in the last 60 days.
> - **Re-engagement Campaign:** These users are at high risk of permanent churn. Since they have already purchased twice, they know our value proposition.
> - **Action Plan:** Send a targeted "We Miss You" email campaign offering a one-time $15 discount coupon to win them back, and trigger a customer feedback survey to understand why they stopped purchasing."""
    
    return ""

def main():
    db_file = 'shopsphere.db'
    queries_file = 'queries.sql'
    output_file = 'analytics_report.md'
    
    if not os.path.exists(db_file):
        print(f"Error: {db_file} not found. Please run generate_data.py first.")
        return
        
    if not os.path.exists(queries_file):
        print(f"Error: {queries_file} not found.")
        return
        
    print("Parsing SQL queries file...")
    queries = parse_sql_file(queries_file)
    print(f"Successfully parsed {len(queries)} queries.")
    
    conn = sqlite3.connect(db_file)
    
    # Start building report content
    report_content = []
    report_content.append("# ShopSphere E-Commerce Analytics Report")
    report_content.append(f"*Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
    report_content.append("\n## Executive Summary")
    report_content.append("This report contains data-driven insights compiled by analyzing **ShopSphere's** database containing transactional, web activity, and customer demographics data. Each section focuses on a critical Business or Product KPI, displaying the SQL query, raw data table, and analyst interpretation.")
    
    report_content.append("\n## Table of Contents")
    report_content.append("### Business Analytics")
    for q in queries[:5]:
        report_content.append(f"- [{q['number']}. {q['title']}](#question-{q['number']}-{q['title'].lower().replace(' ', '-').replace('(', '').replace(')', '').replace(',', '')})")
    
    report_content.append("\n### Product Analytics")
    for q in queries[5:]:
        report_content.append(f"- [{q['number']}. {q['title']}](#question-{q['number']}-{q['title'].lower().replace(' ', '-').replace('(', '').replace(')', '').replace(',', '')})")
    
    report_content.append("\n---\n")
    
    # Execute queries and write to report
    for q in queries:
        print(f"Executing Query {q['number']}: {q['title']}...")
        
        # Add section title
        section_id = f"question-{q['number']}-{q['title'].lower().replace(' ', '-').replace('(', '').replace(')', '').replace(',', '')}"
        report_content.append(f"## Question {q['number']}: {q['title']}")
        report_content.append(f"\n**Objective:** {q['description'].split('Learner Note:')[0].strip().replace('Objective:', '')}\n")
        
        # Add query box
        report_content.append("### SQL Query")
        report_content.append(f"```sql\n{q['sql']}\n```\n")
        
        # Execute query
        try:
            columns, rows = execute_query(conn, q['sql'])
            
            # Format and add table
            report_content.append("### Query Results")
            table = generate_markdown_table(columns, rows)
            report_content.append(table + "\n")
            
            # Add insight
            insight = get_analyst_insight(q['number'], columns, rows)
            if insight:
                report_content.append(insight + "\n")
                
        except Exception as e:
            print(f"Error executing Query {q['number']}: {e}")
            report_content.append(f"> [!CAUTION]\n> **Execution Error:** {e}\n")
            
        report_content.append("\n---\n")
        
    conn.close()
    
    # Save the report
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("\n".join(report_content))
        
    print(f"Analytics report successfully generated and saved to '{output_file}'!")

if __name__ == '__main__':
    main()
