# Time-record import pipeline

The time-record import endpoint accepts CSV files with the required columns:
`employee_no`, `work_date`, `time_in`, `time_out`, and `break_minutes`.

1. **Acquire:** validate the uploaded file and read its contents.
2. **Validate:** check employees, employment status, dates, times, break durations, and duplicates.
3. **Store:** save accepted time records and rejected-row details.
4. **Report:** record import counts and processing status in `csv_imports`,
   `pipeline_runs`, and `pipeline_stage_logs`; return accepted and rejected rows
   to the caller.

An import does not create payroll runs. Payroll is calculated separately only
after a verified rate set is in effect for the entire payroll period.
