import plotly.graph_objects as go
import pandas as pd
import numpy as np


# ============================================================
# GLOBAL VISUALIZATION SETTINGS
# ============================================================

#Tyre compound colors
TYRE_COLORS = {
    'SOFT': '#E10600',
    'MEDIUM': '#FFD700',
    'HARD': '#FFFFFF',
    'INTERMEDIATE': '#00C853',
    'WET': '#0096FF'
}

#Dashboard colors
BACKGROUND_COLOR = '#0B0D10'
GRID_COLOR = '#30343B'
TEXT_COLOR = '#FFFFFF'
SECONDARY_TEXT = '#9CA3AF'

HISTORICAL_COLOR = '#C0C0C0'
OPTIMIZED_COLOR = '#E10600'
PREDICTION_COLOR = '#60A5FA'

POSITIVE_COLOR = '#22C55E'
NEGATIVE_COLOR = '#EF4444'


#Applying consistent graph formatting
def format_figure(fig, title, x_title="", y_title="",
                  height=450):

    fig.update_layout(
        title=title,
        template="plotly_dark",
        paper_bgcolor=BACKGROUND_COLOR,
        plot_bgcolor=BACKGROUND_COLOR,
        height=height,

        font=dict(
            family="Rajdhani, Arial, sans-serif",
            color=TEXT_COLOR,
            size=14
        ),

        title_font=dict(
            size=20
        ),

        xaxis_title=x_title,
        yaxis_title=y_title,

        hovermode="closest",

        legend=dict(
            orientation="h",
            y=-0.20
        ),

        margin=dict(
            l=40,
            r=30,
            t=70,
            b=90
        )
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor=GRID_COLOR
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor=GRID_COLOR
    )

    return fig


#Creating an empty graph when data is unavailable
def empty_figure(title, message):

    fig = go.Figure()

    fig.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(
            size=16,
            color=SECONDARY_TEXT
        )
    )

    fig = format_figure(fig, title, height=300)

    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)

    return fig


# ============================================================
# 1. HISTORICAL VS. OPTIMIZED TYRE STRATEGY
# ============================================================

def plot_tyre_strategy(baseline, optimal):

    fig = go.Figure()

    compounds = baseline['tyre_compound']

    strategies = {
        'Historical': baseline['stint_length'],
        'Optimized': optimal['optimal_stint_length']
    }

    displayed_compounds = set()

    for strategy, lengths in strategies.items():

        start_lap = 0

        for stint_number, (compound, length) in enumerate(
            zip(compounds, lengths), start=1
        ):

            compound = str(compound).upper()

            color = TYRE_COLORS.get(compound, '#808080')

            text_color = (
                '#000000'
                if compound in ['HARD', 'MEDIUM', 'INTERMEDIATE']
                else '#FFFFFF'
            )

            fig.add_trace(go.Bar(
                x=[length],
                y=[strategy],
                base=[start_lap],
                orientation='h',
                name=compound.title(),
                legendgroup=compound,

                showlegend=(
                    compound not in displayed_compounds
                ),

                marker=dict(
                    color=color,
                    line=dict(
                        color=BACKGROUND_COLOR,
                        width=2
                    )
                ),

                text=[f"{compound[0]} | {length} laps"],
                textposition='inside',
                insidetextanchor='middle',

                textfont=dict(
                    color=text_color,
                    size=14
                ),

                customdata=[[
                    stint_number,
                    start_lap + 1,
                    start_lap + length
                ]],

                hovertemplate=(
                    f"<b>{strategy}</b><br>"
                    f"Compound: {compound}<br>"
                    "Stint: %{customdata[0]}<br>"
                    "Laps: %{customdata[1]}–%{customdata[2]}<br>"
                    "Stint Length: %{x} laps"
                    "<extra></extra>"
                )
            ))

            displayed_compounds.add(compound)

            start_lap += length

    fig = format_figure(
        fig,
        "Historical vs. Optimized Tyre Strategy",
        "Race Lap",
        height=350
    )

    fig.update_layout(
        barmode="overlay",
        bargap=0.35,
        legend_title_text="Tyre Compound"
    )

    fig.update_xaxes(
        range=[0, baseline['total_laps']]
    )

    fig.update_yaxes(
        categoryorder="array",
        categoryarray=["Historical", "Optimized"],
        autorange="reversed",
        showgrid=False
    )

    return fig


# ============================================================
# 2. ACTUAL VS. PREDICTED LAP TIMES
# ============================================================

def plot_lap_times(readset):

    fig = go.Figure()

    for i, (stint_number, stints) in enumerate(
        readset.groupby('stint_number')
    ):

        stints = stints.sort_values('lap_number')

        compound = str(stints['compound'].iloc[0]).upper()

        color = TYRE_COLORS.get(compound, '#808080')

        #Actual lap times
        fig.add_trace(go.Scatter(
            x=stints['lap_number'],
            y=stints['lap_duration'],
            mode='markers',

            name=f"Stint {stint_number} - {compound.title()}",

            marker=dict(
                color=color,
                size=7,
                opacity=0.85
            ),

            customdata=stints[['stint_lap', 'tyre_age']],

            hovertemplate=(
                f"<b>Stint {stint_number} - {compound}</b><br>"
                "Race Lap: %{x}<br>"
                "Actual Lap Time: %{y:.3f} s<br>"
                "Stint Lap: %{customdata[0]}<br>"
                "Tyre Age: %{customdata[1]} laps"
                "<extra></extra>"
            )
        ))

        #Predicted lap times
        fig.add_trace(go.Scatter(
            x=stints['lap_number'],
            y=stints['predicted_lap_time'],
            mode='lines',

            name="Predicted Lap Time",
            legendgroup="predicted",
            showlegend=(i == 0),

            line=dict(
                color=PREDICTION_COLOR,
                width=2,
                dash='dash'
            ),

            hovertemplate=(
                "Race Lap: %{x}<br>"
                "Predicted Lap Time: %{y:.3f} s"
                "<extra></extra>"
            )
        ))

    return format_figure(
        fig,
        "Actual vs. Predicted Lap Times",
        "Race Lap",
        "Lap Time (s)"
    )


# ============================================================
# 3. FUEL-ADJUSTED TYRE DEGRADATION
# ============================================================

def plot_tyre_degradation(readset):

    fig = go.Figure()

    for stint_number, stints in readset.groupby('stint_number'):

        stints = stints.sort_values('tyre_age')

        compound = str(stints['compound'].iloc[0]).upper()

        color = TYRE_COLORS.get(compound, '#808080')

        #Fuel-adjusted historical lap times
        fig.add_trace(go.Scatter(
            x=stints['tyre_age'],
            y=stints['adjusted_lap_time'],
            mode='markers',

            name=f"Stint {stint_number} - {compound.title()}",
            legendgroup=f"stint_{stint_number}",

            marker=dict(
                color=color,
                size=7,
                opacity=0.75
            ),

            customdata=stints[['lap_number', 'stint_lap']],

            hovertemplate=(
                f"<b>Stint {stint_number} - {compound}</b><br>"
                "Tyre Age: %{x} laps<br>"
                "Adjusted Lap Time: %{y:.3f} s<br>"
                "Race Lap: %{customdata[0]}"
                "<extra></extra>"
            )
        ))

        #Calculating fuel-adjusted regression line
        adjusted_prediction = (
            stints['predicted_lap_time']
            + stints['adjusted_lap_time']
            - stints['lap_duration']
        )

        fig.add_trace(go.Scatter(
            x=stints['tyre_age'],
            y=adjusted_prediction,
            mode='lines',

            name=f"Stint {stint_number} Regression",
            legendgroup=f"stint_{stint_number}",
            showlegend=False,

            line=dict(
                color=color,
                width=2.5,
                dash='dash'
            ),

            hovertemplate=(
                "Tyre Age: %{x} laps<br>"
                "Predicted Adjusted Time: %{y:.3f} s"
                "<extra></extra>"
            )
        ))

    return format_figure(
        fig,
        "Fuel-Adjusted Tyre Degradation",
        "Tyre Age (laps)",
        "Fuel-Adjusted Lap Time (s)"
    )


# ============================================================
# 4. BUILDING LAP-BY-LAP STRATEGY COMPARISONS
# ============================================================

def build_race_time_comparison(results):

    baseline = results['baseline']
    optimization = results['optimization']
    optimal = optimization['optimal_results']

    stint_models = results['stint_data2']
    fuel_effect = results['fuel_effect']

    total_laps = baseline['total_laps']

    historical_stints = sorted(
        baseline['combine_data2']['stint_number'].unique()
    )

    strategies = {
        'Historical': {
            'lengths': baseline['stint_length'],
            'pits': baseline['total_pit']
        },

        'Optimized': {
            'lengths': optimal['optimal_stint_length'],
            'pits': optimal['optimal_pit']
        }
    }

    race_comparison = pd.DataFrame({
        'Race Lap': np.arange(1, total_laps + 1)
    })

    for strategy, information in strategies.items():

        lap_times = []
        race_lap = 1

        #Calculating predicted racing lap times
        for stint_number, length in zip(
            historical_stints,
            information['lengths']
        ):

            slope, intercept = stint_models[stint_number]

            stint_laps = np.arange(1, length + 1)

            race_laps = np.arange(
                race_lap,
                race_lap + length
            )

            predicted_times = (
                slope * stint_laps
                + intercept
                - fuel_effect * (race_laps - 1)
            )

            lap_times.extend(predicted_times)

            race_lap += length

        lap_times = np.asarray(lap_times, dtype=float)

        if len(lap_times) != total_laps:
            raise ValueError("Incorrect simulated race distance.")

        #Adding first-lap loss
        lap_times[0] += baseline['First_Lap_Loss']

        #Adding representative pit-stop losses
        for pit in information['pits']:

            lap_times[pit - 1] += baseline['average_pit_loss']

        #Adding historical slow-lap disruptions
        for _, row in baseline['slow_lap_data'].iterrows():

            lap = int(row['lap_number'])

            lap_times[lap - 1] += row['time_loss']

        #Adding historical pit-related disruptions
        for lap, loss in baseline['pit_disruption_losses'].items():

            lap_times[int(lap) - 1] += loss

        #Calculating cumulative race time
        race_comparison[f'{strategy} Lap Time'] = lap_times

        race_comparison[f'{strategy} Cumulative Time'] = (
            np.cumsum(lap_times)
        )

    #Calculating cumulative strategy advantage
    race_comparison['Strategy Advantage'] = (
        race_comparison['Historical Cumulative Time']
        - race_comparison['Optimized Cumulative Time']
    )

    #Verifying consistency with optimization engine
    assert np.isclose(
        race_comparison['Historical Cumulative Time'].iloc[-1],
        optimal['baseline_simulated_time'],
        atol=0.001,
        rtol=0
    )

    assert np.isclose(
        race_comparison['Optimized Cumulative Time'].iloc[-1],
        optimal['optimal_race_time'],
        atol=0.001,
        rtol=0
    )

    assert np.isclose(
        race_comparison['Strategy Advantage'].iloc[-1],
        optimization['comparison']['potential_time_savings'],
        atol=0.001,
        rtol=0
    )

    return race_comparison


# ============================================================
# 5. CUMULATIVE RACE-TIME COMPARISON
# ============================================================

def plot_cumulative_race_time(results):

    race_comparison = build_race_time_comparison(results)

    fig = go.Figure()

    for strategy, color in [
        ('Historical', HISTORICAL_COLOR),
        ('Optimized', OPTIMIZED_COLOR)
    ]:

        fig.add_trace(go.Scatter(
            x=race_comparison['Race Lap'],
            y=race_comparison[f'{strategy} Cumulative Time'],
            mode='lines',

            name=strategy,

            line=dict(
                color=color,
                width=2.5,
                dash=(
                    'dash'
                    if strategy == 'Historical'
                    else 'solid'
                )
            ),

            hovertemplate=(
                f"<b>{strategy}</b><br>"
                "Race Lap: %{x}<br>"
                "Cumulative Time: %{y:.3f} s"
                "<extra></extra>"
            )
        ))

    return format_figure(
        fig,
        "Cumulative Race-Time Comparison",
        "Race Lap",
        "Cumulative Race Time (s)"
    )


# ============================================================
# 6. STRATEGY ADVANTAGE
# ============================================================

def plot_strategy_advantage(results):

    race_comparison = build_race_time_comparison(results)

    fig = go.Figure()

    advantage = race_comparison['Strategy Advantage']

    #Positive strategy advantage
    fig.add_trace(go.Scatter(
        x=race_comparison['Race Lap'],
        y=advantage.clip(lower=0),

        mode='none',
        fill='tozeroy',

        name="Optimized Strategy Ahead",
        fillcolor='rgba(34, 197, 94, 0.25)',

        hoverinfo='skip'
    ))

    #Negative strategy advantage
    fig.add_trace(go.Scatter(
        x=race_comparison['Race Lap'],
        y=advantage.clip(upper=0),

        mode='none',
        fill='tozeroy',

        name="Optimized Strategy Behind",
        fillcolor='rgba(239, 68, 68, 0.25)',

        hoverinfo='skip'
    ))

    #Strategy advantage line
    fig.add_trace(go.Scatter(
        x=race_comparison['Race Lap'],
        y=advantage,
        mode='lines',

        name="Strategy Advantage",

        line=dict(
            color=TEXT_COLOR,
            width=2.5
        ),

        hovertemplate=(
            "Race Lap: %{x}<br>"
            "Optimized Advantage: %{y:+.3f} s"
            "<extra></extra>"
        )
    ))

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color=SECONDARY_TEXT
    )

    return format_figure(
        fig,
        "Cumulative Strategy Advantage",
        "Race Lap",
        "Historical − Optimized Time (s)"
    )


# ============================================================
# 7. PIT-STOP OPTIMIZATION HEATMAP
# ============================================================

def plot_strategy_heatmap(optimization):

    rankings = optimization['strategy_rankings'].copy()

    optimal_pit = optimization['optimal_results']['optimal_pit']

    number_of_stops = len(optimal_pit)

    if rankings.empty or number_of_stops == 0:

        return empty_figure(
            "Pit-Stop Optimization Heatmap",
            "No eligible strategies available."
        )

    fig = go.Figure()

    #Handling one-stop strategies
    if number_of_stops == 1:

        rankings['Stop 1'] = rankings['Pit Stop Laps'].apply(
            lambda pits: pits[0]
        )

        rankings = rankings.sort_values('Stop 1')

        fig.add_trace(go.Heatmap(
            x=rankings['Stop 1'],
            y=['One Stop'],

            z=[
                rankings['Time Behind Optimal (s)'].tolist()
            ],

            colorscale='RdYlGn_r',

            colorbar=dict(
                title="Time Lost (s)"
            ),

            hovertemplate=(
                "Pit Stop Lap: %{x}<br>"
                "Time Behind Optimal: %{z:.3f} s"
                "<extra></extra>"
            )
        ))

        fig.add_trace(go.Scatter(
            x=[optimal_pit[0]],
            y=['One Stop'],
            mode='markers',

            marker=dict(
                symbol='square-open',
                size=22,
                color=TEXT_COLOR,
                line=dict(width=3)
            ),

            name="Optimal Strategy"
        ))

        return format_figure(
            fig,
            "One-Stop Strategy Optimization",
            "Pit Stop Lap",
            height=300
        )

    #Handling two or more pit stops
    #Additional stops are fixed at their optimal positions
    if number_of_stops > 2:

        rankings = rankings[
            rankings['Pit Stop Laps'].apply(
                lambda pits: list(pits[2:]) == list(optimal_pit[2:])
            )
        ].copy()

    rankings['Stop 1'] = rankings['Pit Stop Laps'].apply(
        lambda pits: pits[0]
    )

    rankings['Stop 2'] = rankings['Pit Stop Laps'].apply(
        lambda pits: pits[1]
    )

    heatmap_data = rankings.pivot(
        index='Stop 2',
        columns='Stop 1',
        values='Time Behind Optimal (s)'
    )

    #Preserving gaps between feasible pit-stop combinations
    heatmap_data = heatmap_data.reindex(
        index=range(
            int(heatmap_data.index.min()),
            int(heatmap_data.index.max()) + 1
        ),

        columns=range(
            int(heatmap_data.columns.min()),
            int(heatmap_data.columns.max()) + 1
        )
    )

    fig.add_trace(go.Heatmap(
        x=heatmap_data.columns,
        y=heatmap_data.index,
        z=heatmap_data.values,

        colorscale='RdYlGn_r',

        colorbar=dict(
            title="Time Lost (s)"
        ),

        hoverongaps=False,
        xgap=2,
        ygap=2,

        hovertemplate=(
            "First Pit Stop: Lap %{x}<br>"
            "Second Pit Stop: Lap %{y}<br>"
            "Time Behind Optimal: %{z:.3f} s"
            "<extra></extra>"
        )
    ))

    #Highlighting optimal strategy
    fig.add_trace(go.Scatter(
        x=[optimal_pit[0]],
        y=[optimal_pit[1]],
        mode='markers',

        marker=dict(
            symbol='square-open',
            size=22,
            color=TEXT_COLOR,
            line=dict(width=3)
        ),

        name="Optimal Strategy"
    ))

    title = "Pit-Stop Optimization Heatmap"

    if number_of_stops > 2:

        fixed_stops = ", ".join(
            str(lap) for lap in optimal_pit[2:]
        )

        title += f"<br><sup>Additional stops fixed at: {fixed_stops}</sup>"

    fig = format_figure(
        fig,
        title,
        "First Pit Stop (Lap)",
        "Second Pit Stop (Lap)",
        height=500
    )

    fig.update_xaxes(dtick=1)
    fig.update_yaxes(dtick=1)

    return fig


# ============================================================
# 8. FUEL DEGRADATION SENSITIVITY
# ============================================================

def plot_fuel_sensitivity(results):

    fig = go.Figure()

    models = results['sensitivity_models']

    ordered_stints = results['drive4'].sort_values(
        'stint_number'
    )

    fuel_scenarios = sorted(models)

    for _, stint in ordered_stints.iterrows():

        stint_number = stint['stint_number']

        compound = str(stint['compound']).upper()

        color = TYRE_COLORS.get(compound, '#808080')

        slopes = [
            models[fuel][stint_number][0]
            for fuel in fuel_scenarios
        ]

        fig.add_trace(go.Scatter(
            x=fuel_scenarios,
            y=slopes,
            mode='lines+markers',

            name=f"Stint {stint_number} - {compound.title()}",

            line=dict(
                color=color,
                width=2
            ),

            marker=dict(
                size=8,
                symbol=(
                    ['circle', 'square', 'diamond', 'triangle-up']
                    [(int(stint_number) - 1) % 4]
                )
            ),

            hovertemplate=(
                "Fuel Effect: %{x:.2f} s/lap<br>"
                "Degradation Rate: %{y:+.4f} s/lap"
                "<extra></extra>"
            )
        ))

    fig.add_vline(
        x=results['fuel_effect'],
        line_dash="dash",
        line_color=PREDICTION_COLOR
    )

    return format_figure(
        fig,
        "Tyre Degradation Sensitivity to Fuel Effect",
        "Fuel Effect (s/lap)",
        "Estimated Degradation Rate (s/lap)"
    )


# ============================================================
# 9. STRATEGY SENSITIVITY
# ============================================================

def plot_strategy_sensitivity(results):

    sensitivity = results['optimization']['sensitivity_results']

    fig = go.Figure()

    pit_stop_labels = sensitivity['Optimal Pit Stops'].apply(
        lambda pits: ", ".join(str(pit) for pit in pits)
    )

    colors = [
        OPTIMIZED_COLOR
        if np.isclose(fuel, results['fuel_effect'])
        else HISTORICAL_COLOR

        for fuel in sensitivity['Fuel Effect']
    ]

    fig.add_trace(go.Bar(
        x=[
            f"{fuel:.2f}"
            for fuel in sensitivity['Fuel Effect']
        ],

        y=sensitivity['Potential Time Savings'],

        marker_color=colors,

        text=sensitivity['Potential Time Savings'].apply(
            lambda value: f"{value:.3f} s"
        ),

        textposition='outside',

        customdata=pit_stop_labels,

        hovertemplate=(
            "Fuel Effect: %{x} s/lap<br>"
            "Potential Savings: %{y:.3f} s<br>"
            "Optimal Stops: %{customdata}"
            "<extra></extra>"
        )
    ))

    fig = format_figure(
        fig,
        "Strategy Sensitivity to Fuel Assumptions",
        "Fuel Effect (s/lap)",
        "Potential Time Savings (s)"
    )

    fig.update_layout(showlegend=False)

    fig.update_xaxes(type="category")

    fig.update_yaxes(rangemode="tozero")

    return fig


# ============================================================
# 10. HELD-OUT MODEL VALIDATION
# ============================================================

def plot_validation(results):

    validation_data = results['validation_data']

    if validation_data.empty:

        return empty_figure(
            "Held-Out Model Validation",
            "Insufficient data for held-out validation."
        )

    fig = go.Figure()

    for i, (stint_number, stints) in enumerate(
        validation_data.groupby('stint_number')
    ):

        stints = stints.sort_values('lap_number')

        compound = str(stints['compound'].iloc[0]).upper()

        color = TYRE_COLORS.get(compound, '#808080')

        #Actual held-out laps
        fig.add_trace(go.Scatter(
            x=stints['lap_number'],
            y=stints['lap_duration'],

            mode='markers',

            name=f"Stint {stint_number} - {compound.title()}",

            marker=dict(
                color=color,
                size=9
            ),

            hovertemplate=(
                "Race Lap: %{x}<br>"
                "Actual Lap Time: %{y:.3f} s"
                "<extra></extra>"
            )
        ))

        #Held-out predictions
        fig.add_trace(go.Scatter(
            x=stints['lap_number'],
            y=stints['predicted_lap_time'],

            mode='lines+markers',

            name="Held-Out Prediction",
            legendgroup="validation_prediction",

            showlegend=(i == 0),

            line=dict(
                color=PREDICTION_COLOR,
                dash='dash',
                width=2
            ),

            marker=dict(
                symbol='x',
                size=8
            ),

            hovertemplate=(
                "Race Lap: %{x}<br>"
                "Predicted Lap Time: %{y:.3f} s"
                "<extra></extra>"
            )
        ))

    return format_figure(
        fig,
        "Held-Out Actual vs. Predicted Lap Times",
        "Race Lap",
        "Lap Time (s)"
    )


# ============================================================
# 11. IN-SAMPLE VS. HELD-OUT MODEL ACCURACY
# ============================================================

def plot_accuracy_comparison(results):

    accuracy = results['accuracy_comparison']

    if accuracy.empty:

        return empty_figure(
            "Model Accuracy Comparison",
            "Held-out accuracy metrics are unavailable."
        )

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=accuracy['Metric'],
        y=accuracy['In-Sample'],

        name="In-Sample",

        marker_color=HISTORICAL_COLOR,

        text=accuracy['In-Sample'].apply(
            lambda value: f"{value:.4f}"
        ),

        textposition='outside',

        hovertemplate=(
            "%{x}<br>"
            "In-Sample Error: %{y:.4f} s"
            "<extra></extra>"
        )
    ))

    fig.add_trace(go.Bar(
        x=accuracy['Metric'],
        y=accuracy['Held-Out'],

        name="Held-Out",

        marker_color=OPTIMIZED_COLOR,

        text=accuracy['Held-Out'].apply(
            lambda value: f"{value:.4f}"
        ),

        textposition='outside',

        hovertemplate=(
            "%{x}<br>"
            "Held-Out Error: %{y:.4f} s"
            "<extra></extra>"
        )
    ))

    fig = format_figure(
        fig,
        "In-Sample vs. Held-Out Model Accuracy",
        "Accuracy Metric",
        "Prediction Error (s)",
        height=400
    )

    fig.update_layout(barmode='group')

    fig.update_yaxes(rangemode="tozero")

    return fig


# ============================================================
# 12. INDIVIDUAL STINT ACCURACY
# ============================================================

def plot_stint_accuracy(results):

    validation = results['validation_accuracy']

    accuracy = validation['validation_stint_accuracy']

    if accuracy.empty:

        return empty_figure(
            "Individual Stint Accuracy",
            "No held-out stint accuracy available."
        )

    fig = go.Figure()

    stint_labels = [
        f"Stint {stint} - {compound.title()}"

        for stint, compound in zip(
            accuracy['Stint'],
            accuracy['Compound']
        )
    ]

    fig.add_trace(go.Bar(
        x=stint_labels,
        y=accuracy['MAE'],

        name="MAE",

        marker_color=HISTORICAL_COLOR,

        customdata=accuracy['Testing Laps'],

        hovertemplate=(
            "%{x}<br>"
            "MAE: %{y:.4f} s<br>"
            "Testing Laps: %{customdata}"
            "<extra></extra>"
        )
    ))

    fig.add_trace(go.Bar(
        x=stint_labels,
        y=accuracy['RMSE'],

        name="RMSE",

        marker_color=OPTIMIZED_COLOR,

        customdata=accuracy['Testing Laps'],

        hovertemplate=(
            "%{x}<br>"
            "RMSE: %{y:.4f} s<br>"
            "Testing Laps: %{customdata}"
            "<extra></extra>"
        )
    ))

    fig = format_figure(
        fig,
        "Held-Out Accuracy by Tyre Stint",
        "Tyre Stint",
        "Prediction Error (s)",
        height=400
    )

    fig.update_layout(barmode="group")

    fig.update_yaxes(rangemode="tozero")

    return fig


# ============================================================
# 13. PIT-STOP TIME LOSS ANALYSIS
# ============================================================

def plot_pit_losses(results):

    pit_losses = results['pit_loss_results'].copy()

    affected_laps = results['affected_pit_out_laps']

    average_loss = results['average_pit_loss']

    if pit_losses.empty:

        return empty_figure(
            "Pit-Stop Loss Analysis",
            "No pit-stop loss estimates available."
        )

    pit_losses['pit_loss'] = pd.to_numeric(
        pit_losses['pit_loss'],
        errors='coerce'
    )

    #Removing non-finite values from the graph
    pit_losses = pit_losses[
        np.isfinite(pit_losses['pit_loss'])
    ].copy()

    if pit_losses.empty:

        return empty_figure(
            "Pit-Stop Loss Analysis",
            "No finite pit-stop loss estimates available."
        )

    pit_losses['Status'] = [
        'Excluded'
        if lap in affected_laps or loss <= 0
        else 'Included'

        for lap, loss in zip(
            pit_losses['lap_number'],
            pit_losses['pit_loss']
        )
    ]

    fig = go.Figure()

    for status, color in [
        ('Included', HISTORICAL_COLOR),
        ('Excluded', NEGATIVE_COLOR)
    ]:

        selected = pit_losses[
            pit_losses['Status'] == status
        ]

        if selected.empty:
            continue

        fig.add_trace(go.Bar(
            x=[
                f"Pit-Out Lap {int(lap)}"
                for lap in selected['lap_number']
            ],

            y=selected['pit_loss'],

            name=status,

            marker_color=color,

            text=selected['pit_loss'].apply(
                lambda value: f"{value:.3f} s"
            ),

            textposition='outside',

            hovertemplate=(
                "%{x}<br>"
                "Estimated Pit Loss: %{y:.3f} s<br>"
                f"Average Calculation: {status}"
                "<extra></extra>"
            )
        ))

    fig.add_hline(
        y=average_loss,

        line_dash="dash",
        line_color=PREDICTION_COLOR,

        annotation_text=f"Average: {average_loss:.3f} s"
    )

    return format_figure(
        fig,
        "Estimated Pit-Stop Time Loss",
        "Pit Stop",
        "Time Loss (s)",
        height=400
    )


# ============================================================
# 14. REGULATORY STRATEGY FILTERING
# ============================================================

def plot_regulation_breakdown(optimization):

    categories = [
        'Accepted',
        'Mathematically Rejected',
        'Regulation Rejected'
    ]

    values = [
        optimization['valid_strategies'],
        optimization['mathematical_rejected'],
        optimization['regulation_rejected']
    ]

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=categories,
        y=values,

        marker_color=[
            POSITIVE_COLOR,
            HISTORICAL_COLOR,
            NEGATIVE_COLOR
        ],

        text=[
            f"{value:,}"
            for value in values
        ],

        textposition='outside',

        hovertemplate=(
            "%{x}<br>"
            "Strategies: %{y:,}"
            "<extra></extra>"
        )
    ))

    fig = format_figure(
        fig,
        "Strategy Eligibility Breakdown",
        "Strategy Classification",
        "Number of Strategies",
        height=400
    )

    fig.update_layout(showlegend=False)

    fig.update_yaxes(rangemode="tozero")

    return fig