-- Canonical Customers Table
-- Denormalizes customer, address, demographics, household, and income data
-- into a single comprehensive customer view

CREATE TABLE IF NOT EXISTS customers AS
SELECT
    -- Customer IDs and basic info
    c.c_customer_sk AS customer_key,
    c.c_customer_id AS customer_id,
    c.c_salutation AS salutation,
    c.c_first_name AS first_name,
    c.c_last_name AS last_name,
    c.c_preferred_cust_flag AS is_preferred_customer,
    c.c_login AS login,
    c.c_email_address AS email,

    -- Customer birth information
    c.c_birth_day AS birth_day,
    c.c_birth_month AS birth_month,
    c.c_birth_year AS birth_year,
    c.c_birth_country AS birth_country,

    -- Customer milestones
    dd1.d_date AS first_sales_date,
    dd2.d_date AS first_shipto_date,
    c.c_last_review_date AS last_review_date,

    -- Address information
    ca.ca_address_sk AS address_key,
    ca.ca_address_id AS address_id,
    ca.ca_street_number AS street_number,
    ca.ca_street_name AS street_name,
    ca.ca_street_type AS street_type,
    ca.ca_suite_number AS suite_number,
    ca.ca_city AS city,
    ca.ca_county AS county,
    ca.ca_state AS state,
    ca.ca_zip AS zip,
    ca.ca_country AS country,
    ca.ca_gmt_offset AS gmt_offset,
    ca.ca_location_type AS location_type,

    -- Customer demographics
    cd.cd_demo_sk AS demo_key,
    cd.cd_gender AS gender,
    cd.cd_marital_status AS marital_status,
    cd.cd_education_status AS education_status,
    cd.cd_purchase_estimate AS purchase_estimate,
    cd.cd_credit_rating AS credit_rating,
    cd.cd_dep_count AS dependent_count,
    cd.cd_dep_employed_count AS dependents_employed_count,
    cd.cd_dep_college_count AS dependents_college_count,

    -- Household demographics
    hd.hd_demo_sk AS household_demo_key,
    hd.hd_buy_potential AS household_buy_potential,
    hd.hd_dep_count AS household_dependent_count,
    hd.hd_vehicle_count AS household_vehicle_count,

    -- Income band
    ib.ib_income_band_sk AS income_band_key,
    ib.ib_lower_bound AS income_lower_bound,
    ib.ib_upper_bound AS income_upper_bound

FROM customer c
LEFT JOIN customer_address ca ON c.c_current_addr_sk = ca.ca_address_sk
LEFT JOIN customer_demographics cd ON c.c_current_cdemo_sk = cd.cd_demo_sk
LEFT JOIN household_demographics hd ON c.c_current_hdemo_sk = hd.hd_demo_sk
LEFT JOIN income_band ib ON hd.hd_income_band_sk = ib.ib_income_band_sk
LEFT JOIN date_dim dd1 ON c.c_first_sales_date_sk = dd1.d_date_sk
LEFT JOIN date_dim dd2 ON c.c_first_shipto_date_sk = dd2.d_date_sk;

-- Create indexes for better query performance
CREATE INDEX idx_customers_customer_key ON customers(customer_key);
CREATE INDEX idx_customers_email ON customers(email);
CREATE INDEX idx_customers_state ON customers(state);
CREATE INDEX idx_customers_city ON customers(city);
