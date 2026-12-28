-- 1. Trips and revenue per month
SELECT source_month, count(*) AS trips, round(sum(total_amount), 2) AS revenue
FROM trips GROUP BY source_month ORDER BY source_month;

-- 2. Ten busiest pickup zones
SELECT PULocationID, count(*) AS trips, round(avg(total_amount), 2) AS avg_total
FROM trips GROUP BY PULocationID ORDER BY trips DESC LIMIT 10;

-- 3. Demand and speed by hour of day (zero-length trips left out)
SELECT hour(tpep_pickup_datetime) AS pickup_hour, count(*) AS trips,
        round(avg(date_diff('second', tpep_pickup_datetime,
                              tpep_dropoff_datetime)) / 60, 1) AS avg_minutes
FROM trips WHERE tpep_dropoff_datetime > tpep_pickup_datetime
GROUP BY pickup_hour ORDER BY pickup_hour;

-- 4. Why rows were rejected
SELECT source_month, reason, count(*) AS rows
FROM quarantine GROUP BY source_month, reason ORDER BY source_month, rows DESC;

-- 5. Run history
SELECT * FROM runs ORDER BY finished_at;
