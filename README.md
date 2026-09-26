# Chapter 5 numerical model

Illustrative implementation of the current Chapter 5. Uses only the Python standard library; no packages to install. Parameters are **not calibrated empirical estimates**. Edit `Parameters` and the named cases in `scenarios()` in `model.py`. Run `python model.py` (Windows: `py model.py`). The terminal prints the headline results and creates `results.csv` in this folder.

Definitions: A and B determine demand V(s) = max{0, A − B(s/2 + c̃_P)}. gamma is the inventory cost coefficient. Each r is a marginal cost per unit of cash or securities mobilised, in units consistent with the spread. eta_D is deferred netting; atomic eta = 0. tau is settlement-risk exposure; m is marginal risk cost. S_bar_M is available market-maker securities. These inputs must use consistent units and a common settlement horizon.

For agent i, resource cost c_i = (1−eta)(r_i_cash+r_i_securities)/2; risk extension c̃_i = c_i + m_i*tau. Unconstrained V = max{0, [A−B(c̃_M+c̃_P)]/(2+gamma*B)}. Capacity = 2*S_bar_M/(1−eta); actual V is their minimum. If capacity binds, the spread is 2[(A−V)/B−c̃_P], otherwise it is 2[c̃_M+(gamma+1/B)V]. The participant pays t_P = spread/2+c̃_P. The market maker's profit uses the Chapter 5 objective. When trade is zero, the spread is undefined and recorded as blank.

The `threshold` columns compare (m_M+m_P)(tau_D−tau_A) against eta_D*sum(r)/2. This threshold applies to **unconstrained** volume; use the actual volumes to assess the full equilibrium. The `zero_cost_capacity` case isolates the physical capacity channel. In `market_maker_cost` and `participant_cost`, sum(r) is held fixed. The script does not infer causal empirical magnitudes, dynamically choose securities stock, or model separate cash and securities netting parameters.
