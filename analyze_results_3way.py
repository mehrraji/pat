#!/usr/bin/env python3
"""
Analyze PAT TSN Simulation Results - 3-way Comparison
Compares NoAuth, PAT, and NaiveAuth configurations
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

def parse_scalar_file(filepath):
    """Parse OMNeT++ .sca file and extract end-to-end delay statistics"""
    stats = {}
    
    with open(filepath, 'r') as f:
        lines = f.readlines()
    
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        # Look for statistic lines with endToEndDelay
        if line.startswith('statistic') and 'endToEndDelay' in line:
            parts = line.split()
            if len(parts) >= 3:
                module = parts[1]
                stat_name = parts[2]
                
                # Parse histogram data
                stat_data = {'module': module, 'stat_name': stat_name}
                
                # Read subsequent lines for field values
                i += 1
                while i < len(lines):
                    field_line = lines[i].strip()
                    if field_line.startswith('field'):
                        field_parts = field_line.split()
                        if len(field_parts) >= 3:
                            field_name = field_parts[1]
                            field_value = field_parts[2]
                            try:
                                stat_data[field_name] = float(field_value)
                            except ValueError:
                                stat_data[field_name] = field_value
                    elif field_line.startswith('bin') or field_line.startswith('statistic') or field_line.startswith('scalar') or field_line.startswith('par'):
                        break
                    i += 1
                
                if 'count' in stat_data and stat_data['count'] > 0:
                    # Determine traffic type
                    if 'app[0]' in module:
                        stats['TT'] = stat_data
                    elif 'app[1]' in module:
                        stats['BE'] = stat_data
                continue
        i += 1
    
    return stats

def analyze_experiment(results_dir, exp_name):
    """Analyze all runs for an experiment"""
    results_path = Path(results_dir)
    
    tt_means = []
    be_means = []
    all_tt_stats = []
    
    # Find all scalar files for this experiment
    sca_files = sorted(results_path.glob(f'{exp_name}-*.sca'))
    
    print(f"\n{exp_name}:")
    print(f"  Found {len(sca_files)} result files")
    
    # Extract statistics from each run
    for sca_file in sca_files:
        stats = parse_scalar_file(sca_file)
        
        if 'TT' in stats:
            tt_mean = stats['TT'].get('mean', 0) * 1000  # Convert to ms
            tt_means.append(tt_mean)
            all_tt_stats.append(stats['TT'])
        
        if 'BE' in stats:
            be_mean = stats['BE'].get('mean', 0) * 1000
            be_means.append(be_mean)
    
    print(f"  TT traffic samples: {len(tt_means)}")
    print(f"  BE traffic samples: {len(be_means)}")
    
    # Calculate aggregate statistics
    summary = {}
    if tt_means:
        tt_array = np.array(tt_means)
        summary['TT'] = {
            'mean': np.mean(tt_array),
            'median': np.median(tt_array),
            'std': np.std(tt_array),
            'min': np.min(tt_array),
            'max': np.max(tt_array),
            'count': len(tt_array)
        }
        print(f"\n  TT Traffic Latency (ms):")
        print(f"    Mean: {summary['TT']['mean']:.6f}")
        print(f"    Std Dev: {summary['TT']['std']:.6f}")
        print(f"    Min: {summary['TT']['min']:.6f}")
        print(f"    Max: {summary['TT']['max']:.6f}")
    
    if be_means:
        be_array = np.array(be_means)
        summary['BE'] = {
            'mean': np.mean(be_array),
            'median': np.median(be_array),
            'std': np.std(be_array),
            'min': np.min(be_array),
            'max': np.max(be_array),
            'count': len(be_array)
        }
        print(f"\n  BE Traffic Latency (ms):")
        print(f"    Mean: {summary['BE']['mean']:.6f}")
        print(f"    Std Dev: {summary['BE']['std']:.6f}")
    
    return tt_means, summary

def plot_3way_comparison(noauth_data, pat_data, naive_data, 
                         noauth_stats, pat_stats, naive_stats,
                         output_file='latency_comparison_3way.png'):
    """Create 3-way comparison plots"""
    fig, axes = plt.subplots(2, 2, figsize=(16, 11))
    fig.suptitle('NoAuth vs PAT vs NaiveAuth: TT Traffic Comparison', 
                 fontsize=16, fontweight='bold')
    
    noauth_tt = np.array(noauth_data)
    pat_tt = np.array(pat_data)
    naive_tt = np.array(naive_data)
    
    # 1. Histogram
    ax1 = axes[0, 0]
    bins = np.linspace(min(noauth_tt.min(), pat_tt.min(), naive_tt.min()),
                       max(noauth_tt.max(), pat_tt.max(), naive_tt.max()), 40)
    ax1.hist(noauth_tt, bins=bins, alpha=0.5, label='NoAuth', color='blue', edgecolor='black')
    ax1.hist(pat_tt, bins=bins, alpha=0.5, label='PAT', color='green', edgecolor='black')
    ax1.hist(naive_tt, bins=bins, alpha=0.5, label='NaiveAuth', color='red', edgecolor='black')
    ax1.set_xlabel('End-to-End Latency (ms)')
    ax1.set_ylabel('Frequency')
    ax1.set_title('Latency Distribution')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # 2. Box plots
    ax2 = axes[0, 1]
    box_data = [noauth_tt, pat_tt, naive_tt]
    bp = ax2.boxplot(box_data, labels=['NoAuth', 'PAT', 'NaiveAuth'], patch_artist=True)
    bp['boxes'][0].set_facecolor('lightblue')
    bp['boxes'][1].set_facecolor('lightgreen')
    bp['boxes'][2].set_facecolor('lightcoral')
    ax2.set_ylabel('End-to-End Latency (ms)')
    ax2.set_title('Latency Box Plot')
    ax2.grid(True, alpha=0.3)
    
    # 3. Bar chart comparison
    ax3 = axes[1, 0]
    metrics = ['Mean', 'Std Dev', 'Max']
    noauth_values = [noauth_stats['TT']['mean'], noauth_stats['TT']['std'], noauth_stats['TT']['max']]
    pat_values = [pat_stats['TT']['mean'], pat_stats['TT']['std'], pat_stats['TT']['max']]
    naive_values = [naive_stats['TT']['mean'], naive_stats['TT']['std'], naive_stats['TT']['max']]
    
    x = np.arange(len(metrics))
    width = 0.25
    
    ax3.bar(x - width, noauth_values, width, label='NoAuth', color='lightblue', edgecolor='black')
    ax3.bar(x, pat_values, width, label='PAT', color='lightgreen', edgecolor='black')
    ax3.bar(x + width, naive_values, width, label='NaiveAuth', color='lightcoral', edgecolor='black')
    ax3.set_ylabel('Latency (ms)')
    ax3.set_title('Key Metrics Comparison')
    ax3.set_xticks(x)
    ax3.set_xticklabels(metrics)
    ax3.legend()
    ax3.grid(True, alpha=0.3, axis='y')
    
    # 4. Summary statistics table
    ax4 = axes[1, 1]
    ax4.axis('off')
    
    pat_overhead = pat_stats['TT']['mean'] - noauth_stats['TT']['mean']
    pat_pct = (pat_overhead / noauth_stats['TT']['mean']) * 100
    
    naive_overhead = naive_stats['TT']['mean'] - noauth_stats['TT']['mean']
    naive_pct = (naive_overhead / noauth_stats['TT']['mean']) * 100
    
    summary_text = "TT Traffic Summary (ms)\n" + "="*60 + "\n\n"
    summary_text += f"{'Metric':<12} {'NoAuth':>12} {'PAT':>12} {'NaiveAuth':>12}\n"
    summary_text += "-"*60 + "\n"
    summary_text += f"{'Mean':<12} {noauth_stats['TT']['mean']:>12.6f} {pat_stats['TT']['mean']:>12.6f} {naive_stats['TT']['mean']:>12.6f}\n"
    summary_text += f"{'Std Dev':<12} {noauth_stats['TT']['std']:>12.6f} {pat_stats['TT']['std']:>12.6f} {naive_stats['TT']['std']:>12.6f}\n"
    summary_text += f"{'Min':<12} {noauth_stats['TT']['min']:>12.6f} {pat_stats['TT']['min']:>12.6f} {naive_stats['TT']['min']:>12.6f}\n"
    summary_text += f"{'Max':<12} {noauth_stats['TT']['max']:>12.6f} {pat_stats['TT']['max']:>12.6f} {naive_stats['TT']['max']:>12.6f}\n"
    summary_text += "\n" + "-"*60 + "\n"
    summary_text += f"PAT Overhead:       {pat_overhead:>8.6f} ms ({pat_pct:>5.2f}%)\n"
    summary_text += f"NaiveAuth Overhead: {naive_overhead:>8.6f} ms ({naive_pct:>5.2f}%)\n"
    summary_text += f"Samples: {len(noauth_tt)} per scheme"
    
    ax4.text(0.05, 0.5, summary_text, fontfamily='monospace', fontsize=8.5, verticalalignment='center')
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\nPlot saved to: {output_file}")
    
    return pat_overhead, pat_pct, naive_overhead, naive_pct

def main():
    results_dir = 'results'
    
    print("="*60)
    print("PAT TSN Simulation Results Analysis - 3-Way Comparison")
    print("="*60)
    
    # Analyze all three experiments
    noauth_data, noauth_stats = analyze_experiment(results_dir, 'Exp1_NoAuth')
    pat_data, pat_stats = analyze_experiment(results_dir, 'Exp1_PAT')
    naive_data, naive_stats = analyze_experiment(results_dir, 'Exp1_NaiveAuth')
    
    if noauth_data and pat_data and naive_data:
        # Create comparison plots
        pat_oh, pat_pct, naive_oh, naive_pct = plot_3way_comparison(
            noauth_data, pat_data, naive_data,
            noauth_stats, pat_stats, naive_stats
        )
        
        print("\n" + "="*60)
        print("Summary: Authentication Overhead Comparison")
        print("="*60)
        print(f"PAT overhead:       {pat_oh:.6f} ms ({pat_pct:.2f}%)")
        print(f"NaiveAuth overhead: {naive_oh:.6f} ms ({naive_pct:.2f}%)")
        print(f"\nPAT reduces overhead by: {naive_oh - pat_oh:.6f} ms")
        print(f"Relative improvement: {((naive_oh - pat_oh)/naive_oh)*100:.1f}%")
        
        # Jitter comparison
        print("\n" + "="*60)
        print("Jitter Comparison (Standard Deviation)")
        print("="*60)
        print(f"NoAuth:    {noauth_stats['TT']['std']:.6f} ms")
        print(f"PAT:       {pat_stats['TT']['std']:.6f} ms (preserved)")
        print(f"NaiveAuth: {naive_stats['TT']['std']:.6f} ms")
        
        jitter_increase = naive_stats['TT']['std'] - noauth_stats['TT']['std']
        jitter_pct = (jitter_increase / noauth_stats['TT']['std']) * 100
        print(f"\nNaiveAuth jitter increase: {jitter_increase:.6f} ms ({jitter_pct:.1f}%)")
    else:
        print("\nError: Could not extract latency data from result files.")

if __name__ == '__main__':
    main()
