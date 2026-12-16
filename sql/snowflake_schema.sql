CREATE DATABASE IF NOT EXISTS superstore_snowflake_dw;
USE superstore_snowflake_dw;

DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_sub_category;
DROP TABLE IF EXISTS dim_category;
DROP TABLE IF EXISTS dim_location;
DROP TABLE IF EXISTS dim_state;
DROP TABLE IF EXISTS dim_region;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_date;

-- Normalized Product Hierarchy (3 Tables instead of 1)
CREATE TABLE dim_category (
    category_key INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE dim_sub_category (
    sub_category_key INT AUTO_INCREMENT PRIMARY KEY,
    sub_category_name VARCHAR(50) NOT NULL UNIQUE,
    category_key INT NOT NULL,
    FOREIGN KEY (category_key) REFERENCES dim_category(category_key)
);

CREATE TABLE dim_product (
    product_key INT AUTO_INCREMENT PRIMARY KEY,
    product_id VARCHAR(20) NOT NULL UNIQUE,
    product_name VARCHAR(255) NOT NULL,
    sub_category_key INT NOT NULL,
    FOREIGN KEY (sub_category_key) REFERENCES dim_sub_category(sub_category_key)
);

-- Normalized Location Hierarchy (3 Tables instead of 1)
CREATE TABLE dim_region (
    region_key INT AUTO_INCREMENT PRIMARY KEY,
    region_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE dim_state (
    state_key INT AUTO_INCREMENT PRIMARY KEY,
    state_name VARCHAR(100) NOT NULL,
    country VARCHAR(100) NOT NULL,
    region_key INT NOT NULL,
    FOREIGN KEY (region_key) REFERENCES dim_region(region_key)
);

CREATE TABLE dim_location (
    location_key INT AUTO_INCREMENT PRIMARY KEY,
    postal_code VARCHAR(20) NOT NULL,
    city VARCHAR(100) NOT NULL,
    state_key INT NOT NULL,
    FOREIGN KEY (state_key) REFERENCES dim_state(state_key)
);

-- Unchanged Dimensions
CREATE TABLE dim_customer (
    customer_key INT AUTO_INCREMENT PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL UNIQUE,
    customer_name VARCHAR(100) NOT NULL,
    segment VARCHAR(50) NOT NULL
);

CREATE TABLE dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    day INT NOT NULL,
    month INT NOT NULL,
    month_name VARCHAR(20) NOT NULL,
    quarter INT NOT NULL,
    year INT NOT NULL
);

-- Central Fact Table
CREATE TABLE fact_sales (
    sales_key INT AUTO_INCREMENT PRIMARY KEY,
    order_id VARCHAR(25) NOT NULL,
    ship_mode VARCHAR(50) NOT NULL,
    customer_key INT NOT NULL,
    product_key INT NOT NULL,
    location_key INT NOT NULL,
    order_date_key INT NOT NULL,
    ship_date_key INT NOT NULL,
    sales DECIMAL(10, 2) NOT NULL,
    quantity INT NOT NULL,
    discount DECIMAL(5, 2) NOT NULL,
    profit DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    FOREIGN KEY (product_key) REFERENCES dim_product(product_key),
    FOREIGN KEY (location_key) REFERENCES dim_location(location_key),
    FOREIGN KEY (order_date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (ship_date_key) REFERENCES dim_date(date_key)
);