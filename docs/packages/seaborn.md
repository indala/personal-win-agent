# `seaborn` (>=0.13.0)

> Statistical data visualization built on Matplotlib.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=0.13.0` |
| **Installed Version** | `0.13.2` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `market_profile_analyzer.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `seaborn.set_palette` | `symbol` · Used directly in `raphael`.<br>**Used in:** `market_profile_analyzer.py` |

## Public Functions, Classes & Variables

### `seaborn`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class FacetGrid`** | `class` · Init: `(data, *, row=None, col=None, hue=None, col_wrap=None, sharex=True, sharey=True, height=3, aspect=1, palette=None, row_order=None, col_order=None, hue_order=None, hue_kws=None, dropna=False, legend_out=True, despine=T...` · Attrs: `add_legend`, `apply`, `ax`, `axes`, `axes_dict`, `despine`, `facet_axis`, `facet_data`, `fig`, `figure` · Methods: `add_legend(self, legend_data=None, title=None, label_order=None, adjust_subtitles=False, **kwargs)`, `apply(self, func, *args, **kwargs)`, `despine(self, **kwargs)`, `facet_axis(self, row_i, col_j, modify_state=True)`, `facet_data(self)`<br>Multi-plot grid for plotting conditional relationships. |
| **`class JointGrid`** | `class` · Init: `(data=None, *, x=None, y=None, hue=None, height=6, ratio=5, space=0.2, palette=None, hue_order=None, hue_norm=None, dropna=False, xlim=None, ylim=None, marginal_ticks=False)` · Attrs: `apply`, `fig`, `figure`, `pipe`, `plot`, `plot_joint`, `plot_marginals`, `refline`, `savefig`, `set` · Methods: `apply(self, func, *args, **kwargs)`, `pipe(self, func, *args, **kwargs)`, `plot(self, joint_func, marginal_func, **kwargs)`, `plot_joint(self, func, **kwargs)`, `plot_marginals(self, func, **kwargs)`, `refline(self, *, x=None, y=None, joint=True, marginal=True, color='.5', linestyle='--', **line_kws)`<br>Grid for drawing a bivariate plot with marginal univariate plots. |
| **`class PairGrid`** | `class` · Init: `(data, *, hue=None, vars=None, x_vars=None, y_vars=None, hue_order=None, palette=None, hue_kws=None, corner=False, diag_sharey=True, height=2.5, aspect=1, layout_pad=0.5, despine=True, dropna=False)` · Attrs: `add_legend`, `apply`, `fig`, `figure`, `legend`, `map`, `map_diag`, `map_lower`, `map_offdiag`, `map_upper` · Methods: `add_legend(self, legend_data=None, title=None, label_order=None, adjust_subtitles=False, **kwargs)`, `apply(self, func, *args, **kwargs)`, `map(self, func, **kwargs)`, `map_diag(self, func, **kwargs)`, `map_lower(self, func, **kwargs)`, `map_offdiag(self, func, **kwargs)`<br>Subplot grid for plotting pairwise relationships in a dataset. |
| `axes_style()` | `function` · Signature: `(style=None, rc=None)`<br>Get the parameters that control the general style of the plots. |
| `barplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, order=None, hue_order=None, estimator='mean', errorbar=('ci', 95), n_boot=1000, seed=None, units=None, weights=None, orient=None, color=None, palette=None, saturation=0.75, fil...`<br>Show point estimates and errors as rectangular bars. |
| `blend_palette()` | `function` · Signature: `(colors, n_colors=6, as_cmap=False, input='rgb')`<br>Make a palette that blends between a list of colors. |
| `boxenplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, order=None, hue_order=None, orient=None, color=None, palette=None, saturation=0.75, fill=True, dodge='auto', width=0.8, gap=0, linewidth=None, linecolor=None, width_method='exp...`<br>Draw an enhanced box plot for larger datasets. |
| `boxplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, order=None, hue_order=None, orient=None, color=None, palette=None, saturation=0.75, fill=True, dodge='auto', width=0.8, gap=0, whis=1.5, linecolor='auto', linewidth=None, flier...`<br>Draw a box plot to show distributions with respect to categories. |
| `catplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, row=None, col=None, kind='strip', estimator='mean', errorbar=('ci', 95), n_boot=1000, seed=None, units=None, weights=None, order=None, hue_order=None, row_order=None, col_order...`<br>Figure-level interface for drawing categorical plots onto a FacetGrid. |
| `choose_colorbrewer_palette()` | `function` · Signature: `(data_type, as_cmap=False)`<br>Select a palette from the ColorBrewer set. |
| `choose_cubehelix_palette()` | `function` · Signature: `(as_cmap=False)`<br>Launch an interactive widget to create a sequential cubehelix palette. |
| `choose_dark_palette()` | `function` · Signature: `(input='husl', as_cmap=False)`<br>Launch an interactive widget to create a dark sequential palette. |
| `choose_diverging_palette()` | `function` · Signature: `(as_cmap=False)`<br>Launch an interactive widget to choose a diverging color palette. |
| `choose_light_palette()` | `function` · Signature: `(input='husl', as_cmap=False)`<br>Launch an interactive widget to create a light sequential palette. |
| `clustermap()` | `function` · Signature: `(data, *, pivot_kws=None, method='average', metric='euclidean', z_score=None, standard_scale=None, figsize=(10, 10), cbar_kws=None, row_cluster=True, col_cluster=True, row_linkage=None, col_linkage=None, row_colors=No...`<br>Plot a matrix dataset as a hierarchically-clustered heatmap. |
| `color_palette()` | `function` · Signature: `(palette=None, n_colors=None, desat=None, as_cmap=False)`<br>Return a list of colors or continuous colormap defining a palette. |
| `countplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, order=None, hue_order=None, orient=None, color=None, palette=None, saturation=0.75, fill=True, hue_norm=None, stat='count', width=0.8, dodge='auto', gap=0, log_scale=None, nati...`<br>Show the counts of observations in each categorical bin using bars. |
| `crayon_palette()` | `function` · Signature: `(colors)`<br>Make a palette with color names from Crayola crayons. |
| `crayons` | `variable` · Type: `dict` · Value: `{'Almond': '#EFDECD', 'Antique Brass': '#CD9575', 'Apricot': '#FDD9B5', 'Aquamarine': '...` |
| `cubehelix_palette()` | `function` · Signature: `(n_colors=6, start=0, rot=0.4, gamma=1.0, hue=0.8, light=0.85, dark=0.15, reverse=False, as_cmap=False)`<br>Make a sequential palette from the cubehelix system. |
| `dark_palette()` | `function` · Signature: `(color, n_colors=6, reverse=False, as_cmap=False, input='rgb')`<br>Make a sequential palette that blends from dark to ``color``. |
| `desaturate()` | `function` · Signature: `(color, prop)`<br>Decrease the saturation channel of a color by some percent. |
| `despine()` | `function` · Signature: `(fig=None, ax=None, top=True, right=True, left=False, bottom=False, offset=None, trim=False)`<br>Remove the top and right spines from plot(s). |
| `displot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, row=None, col=None, weights=None, kind='hist', rug=False, rug_kws=None, log_scale=None, legend=True, palette=None, hue_order=None, hue_norm=None, color=None, col_wrap=None, row...`<br>Figure-level interface for drawing distribution plots onto a FacetGrid. |
| `distplot()` | `function` · Signature: `(a=None, bins=None, hist=True, kde=True, rug=False, fit=None, hist_kws=None, kde_kws=None, rug_kws=None, fit_kws=None, color=None, vertical=False, norm_hist=False, axlabel=None, label=None, ax=None, x=None)`<br>DEPRECATED |
| `diverging_palette()` | `function` · Signature: `(h_neg, h_pos, s=75, l=50, sep=1, n=6, center='light', as_cmap=False)`<br>Make a diverging palette between two HUSL colors. |
| `dogplot()` | `function` · Signature: `(*_, **__)`<br>Who's a good boy? |
| `ecdfplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, weights=None, stat='proportion', complementary=False, palette=None, hue_order=None, hue_norm=None, log_scale=None, legend=True, ax=None, **kwargs)`<br>Plot empirical cumulative distribution functions. |
| `get_data_home()` | `function` · Signature: `(data_home=None)`<br>Return a path to the cache directory for example datasets. |
| `get_dataset_names()` | `function` · Signature: `()`<br>Report available example datasets, useful for reporting issues. |
| `heatmap()` | `function` · Signature: `(data, *, vmin=None, vmax=None, cmap=None, center=None, robust=False, annot=None, fmt='.2g', annot_kws=None, linewidths=0, linecolor='white', cbar=True, cbar_kws=None, cbar_ax=None, square=False, xticklabels='auto', y...`<br>Plot rectangular data as a color-encoded matrix. |
| `histplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, weights=None, stat='count', bins='auto', binwidth=None, binrange=None, discrete=None, cumulative=False, common_bins=True, common_norm=True, multiple='layer', element='bars', fi...`<br>Plot univariate or bivariate histograms to show distributions of datasets. |
| `hls_palette()` | `function` · Signature: `(n_colors=6, h=0.01, l=0.6, s=0.65, as_cmap=False)`<br>Return hues with constant lightness and saturation in the HLS system. |
| `husl_palette()` | `function` · Signature: `(n_colors=6, h=0.01, s=0.9, l=0.65, as_cmap=False)`<br>Return hues with constant lightness and saturation in the HUSL system. |
| `jointplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, kind='scatter', height=6, ratio=5, space=0.2, dropna=False, xlim=None, ylim=None, color=None, palette=None, hue_order=None, hue_norm=None, marginal_ticks=False, joint_kws=None,...`<br>Draw a plot of two variables with bivariate and univariate graphs. |
| `kdeplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, weights=None, palette=None, hue_order=None, hue_norm=None, color=None, fill=None, multiple='layer', common_norm=True, common_grid=False, cumulative=False, bw_method='scott', bw...`<br>Plot univariate or bivariate distributions using kernel density estimation. |
| `light_palette()` | `function` · Signature: `(color, n_colors=6, reverse=False, as_cmap=False, input='rgb')`<br>Make a sequential palette that blends from light to ``color``. |
| `lineplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, size=None, style=None, units=None, weights=None, palette=None, hue_order=None, hue_norm=None, sizes=None, size_order=None, size_norm=None, dashes=True, markers=None, style_orde...`<br>Draw a line plot with possibility of several semantic groupings. |
| `lmplot()` | `function` · Signature: `(data, *, x=None, y=None, hue=None, col=None, row=None, palette=None, col_wrap=None, height=5, aspect=1, markers='o', sharex=None, sharey=None, hue_order=None, col_order=None, row_order=None, legend=True, legend_out=N...`<br>Plot data and regression model fits across a FacetGrid. |
| `load_dataset()` | `function` · Signature: `(name, cache=True, data_home=None, **kws)`<br>Load an example dataset from the online repository (requires internet). |
| `move_legend()` | `function` · Signature: `(obj, loc, **kwargs)`<br>Recreate a plot's legend at a new location. |
| `mpl_palette()` | `function` · Signature: `(name, n_colors=6, as_cmap=False)`<br>Return a palette or colormap from the matplotlib registry. |
| `pairplot()` | `function` · Signature: `(data, *, hue=None, hue_order=None, palette=None, vars=None, x_vars=None, y_vars=None, kind='scatter', diag_kind='auto', markers=None, height=2.5, aspect=1, corner=False, dropna=False, plot_kws=None, diag_kws=None, gr...`<br>Plot pairwise relationships in a dataset. |
| `palplot()` | `function` · Signature: `(pal, size=1)`<br>Plot the values in a color palette as a horizontal array. |
| `plotting_context()` | `function` · Signature: `(context=None, font_scale=1, rc=None)`<br>Get the parameters that control the scaling of plot elements. |
| `pointplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, order=None, hue_order=None, estimator='mean', errorbar=('ci', 95), n_boot=1000, seed=None, units=None, weights=None, color=None, palette=None, hue_norm=None, markers=<default>,...`<br>Show point estimates and errors using lines with markers. |
| `regplot()` | `function` · Signature: `(data=None, *, x=None, y=None, x_estimator=None, x_bins=None, x_ci='ci', scatter=True, fit_reg=True, ci=95, n_boot=1000, units=None, seed=None, order=1, logistic=False, lowess=False, robust=False, logx=False, x_partia...`<br>Plot data and a linear regression model fit. |
| `relplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, size=None, style=None, units=None, weights=None, row=None, col=None, col_wrap=None, row_order=None, col_order=None, palette=None, hue_order=None, hue_norm=None, sizes=None, siz...`<br>Figure-level interface for drawing relational plots onto a FacetGrid. |
| `reset_defaults()` | `function` · Signature: `()`<br>Restore all RC params to default settings. |
| `reset_orig()` | `function` · Signature: `()`<br>Restore all RC params to original settings (respects custom rc). |
| `residplot()` | `function` · Signature: `(data=None, *, x=None, y=None, x_partial=None, y_partial=None, lowess=False, order=1, robust=False, dropna=True, label=None, color=None, scatter_kws=None, line_kws=None, ax=None)`<br>Plot the residuals of a linear regression. |
| `rugplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, height=0.025, expand_margins=True, palette=None, hue_order=None, hue_norm=None, legend=True, ax=None, **kwargs)`<br>Plot marginal distributions by drawing ticks along the x and y axes. |
| `saturate()` | `function` · Signature: `(color)`<br>Return a fully saturated color with the same hue. |
| `scatterplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, size=None, style=None, palette=None, hue_order=None, hue_norm=None, sizes=None, size_order=None, size_norm=None, markers=True, style_order=None, legend='auto', ax=None, **kwargs)`<br>Draw a scatter plot with possibility of several semantic groupings. |
| `set()` | `function` · Signature: `(*args, **kwargs)`<br>Alias for :func:`set_theme`, which is the preferred interface. |
| `set_color_codes()` | `function` · Signature: `(palette='deep')`<br>Change how matplotlib color shorthands are interpreted. |
| `set_context()` | `function` · Signature: `(context=None, font_scale=1, rc=None)`<br>Set the parameters that control the scaling of plot elements. |
| `set_hls_values()` | `function` · Signature: `(color, h=None, l=None, s=None)`<br>Independently manipulate the h, l, or s channels of a color. |
| `set_palette()` | `function` · Signature: `(palette, n_colors=None, desat=None, color_codes=False)`<br>Set the matplotlib color cycle using a seaborn palette. |
| `set_style()` | `function` · Signature: `(style=None, rc=None)`<br>Set the parameters that control the general style of the plots. |
| `set_theme()` | `function` · Signature: `(context='notebook', style='darkgrid', palette='deep', font='sans-serif', font_scale=1, color_codes=True, rc=None)`<br>Set aspects of the visual theme for all matplotlib and seaborn plots. |
| `stripplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, order=None, hue_order=None, jitter=True, dodge=False, orient=None, color=None, palette=None, size=5, edgecolor=<default>, linewidth=0, hue_norm=None, log_scale=None, native_sca...`<br>Draw a categorical scatterplot using jitter to reduce overplotting. |
| `swarmplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, order=None, hue_order=None, dodge=False, orient=None, color=None, palette=None, size=5, edgecolor=None, linewidth=0, hue_norm=None, log_scale=None, native_scale=False, formatte...`<br>Draw a categorical scatterplot with points adjusted to be non-overlapping. |
| `violinplot()` | `function` · Signature: `(data=None, *, x=None, y=None, hue=None, order=None, hue_order=None, orient=None, color=None, palette=None, saturation=0.75, fill=True, inner='box', split=False, width=0.8, dodge='auto', gap=0, linewidth=None, linecol...`<br>Draw a patch representing a KDE and add observations or box plot statistics. |
| `xkcd_palette()` | `function` · Signature: `(colors)`<br>Make a palette with color names from the xkcd color survey. |
| `xkcd_rgb` | `variable` · Type: `dict` · Value: `{'acid green': '#8ffe09', 'adobe': '#bd6c48', 'algae': '#54ac68', 'algae green': '#21c3...` |
