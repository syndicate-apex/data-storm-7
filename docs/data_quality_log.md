## 1. Outlet type; whitespace & naming inconsistency

File: `outlet_master.csv`  
Column: `Outlet_Type`

- Values with naming error:
    - `'Grocry'` / `'Grocery'`
    - `'Bakery'` / `'Bakry'`

- Values with leading and trailing whitespaces.
    - `'Eatery'` / `' Eatery '`

Reference:

```
<StringArray>
[  'Grocry',    'Hotel', 'Pharmacy',    'Kiosk',   'Eatery',  'Grocery',
   'Bakery',     'SMMT', ' Eatery ',    'Bakry']
Length: 10, dtype: str
```

Description:

- There should be only 7 unique outlet types.
