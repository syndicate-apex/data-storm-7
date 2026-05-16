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

## 3. Outlet coordinates; duplicate coordinates(0, 0) and invalid SL coordinates

File: `outlet_coordinates.csv`

- Multiple outlets have the same coordinate: 0, 0:

Reference:

```
Outlet_ID    39
Latitude     39
Longitude    39
dtype: int64
```

- Invalid SL coordinates:

Reference:

```
Outlet_ID	Latitude	Longitude	Coordinates_Missing
29	OUT_00030	79.923311	7.188307	0
170	OUT_00171	79.999061	6.706547	0
251	OUT_00252	80.032979	7.134312	0
456	OUT_00457	80.008335	6.712571	0
510	OUT_00511	80.019915	6.866704	0
...	...	...	...	...
19538	OUT_19539	80.219050	5.972490	0
19565	OUT_19566	80.567471	6.225398	0
19643	OUT_19644	80.518262	6.018135	0
19733	OUT_19734	80.401239	6.251365	0
19979	OUT_19980	80.290325	6.032059	0
200 rows × 4 columns
```

Description:

- Latitude and longitude are zero in 40 rows (first occurrence inclusive).
- Latitude and longitude are swapped in 200 rows.

## 4. Transaction History; volume and bill have negative values

File: `transactions_history_final.csv`

- **Both** volume and bill are negative:

Reference:

```
# ((df["Volume_Liters"] < 0) & (df["Total_Bill_Value"] < 0)).sum()
```

```
np.int64(4753)
```

```
# ((df["Volume_Liters"] < 0) | (df["Total_Bill_Value"] < 0)).sum()
```

```
np.int64(4753)
```
