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

## 2. Outlet size; naming inconsistency and null values

File: `outlet_master.csv`  
Column: `Outlet_Size`

- Values with naming error:
    - `'Small'` / `'small'`

Reference:

```
<StringArray>
['Medium', 'Small', 'Large', 'Extra Large', nan, 'small']
Length: 6, dtype: str
```

- Null values.

Reference:

```
Outlet_ID	Outlet_Size	Cooler_Count	Outlet_Type
24	OUT_00025	NaN	0	Grocery
70	OUT_00071	NaN	5	Grocery
72	OUT_00073	NaN	1	Hotel
142	OUT_00143	NaN	2	Hotel
183	OUT_00184	NaN	1	Hotel
...	...	...	...	...
19699	OUT_19700	NaN	2	SMMT
19710	OUT_19711	NaN	0	Bakery
19869	OUT_19870	NaN	0	Bakery
19929	OUT_19930	NaN	0	Grocery
19972	OUT_19973	NaN	2	Bakery
196 rows × 4 columns
```

## 3. Outlet coordinates; duplicate coordinates(0, 0)

File: `outlet_coordinates.csv`

- Multiple outlets have the same coordinate: 0, 0:

Reference:

```
Outlet_ID    39
Latitude     39
Longitude    39
dtype: int64
```
