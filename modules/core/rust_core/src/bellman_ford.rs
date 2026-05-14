use pyo3::prelude::*;
use std::collections::HashMap;

/// Bellman-Ford negative cycle detection for arbitrage.
/// Takes a nested price map: {from_token: {to_token: price}}
/// Returns JSON string: [{route: [token, ...], profit_pct: f64, length: int}]
#[pyfunction]
pub fn find_negative_cycles(
    prices: HashMap<String, HashMap<String, f64>>,
    tokens: Vec<String>,
    max_cycles: usize,
    min_profit_pct: f64,
) -> String {
    let n = tokens.len();
    if n < 2 {
        return "[]".to_string();
    }

    let mut dist = vec![vec![f64::INFINITY; n]; n];
    let mut nxt = vec![vec![-1isize; n]; n];

    for i in 0..n {
        dist[i][i] = 0.0;
        nxt[i][i] = i as isize;
    }

    for i in 0..n {
        if let Some(from_map) = prices.get(&tokens[i]) {
            for j in 0..n {
                if i == j { continue; }
                if let Some(&p) = from_map.get(&tokens[j]) {
                    if p > 0.0 {
                        dist[i][j] = -p.ln();
                        nxt[i][j] = j as isize;
                    }
                }
            }
        }
    }

    for k in 0..n {
        for i in 0..n {
            if dist[i][k].is_infinite() { continue; }
            for j in 0..n {
                if dist[k][j].is_infinite() { continue; }
                let nd = dist[i][k] + dist[k][j];
                if nd < dist[i][j] - 1e-12 {
                    dist[i][j] = nd;
                    nxt[i][j] = nxt[i][k];
                }
            }
        }
    }

    let mut cycles: Vec<(f64, String)> = Vec::new();
    for i in 0..n {
        if dist[i][i] < -1e-12 {
            let profit_pct = ((-dist[i][i]).exp() - 1.0) * 100.0;
            if profit_pct >= min_profit_pct {
                let mut route = Vec::new();
                let mut visited = std::collections::HashSet::new();
                let mut u = i as isize;
                while !visited.contains(&u) && u != -1 {
                    visited.insert(u);
                    route.push(tokens[u as usize].clone());
                    u = nxt[u as usize][i];
                    if u == i as isize {
                        route.push(tokens[i].clone());
                        break;
                    }
                }
                if route.len() >= 3 {
                    let route_json: Vec<String> = route.iter().map(|s| format!("\"{}\"", s)).collect();
                    let pct_str = format!("{:.4}", profit_pct);
                    cycles.push((profit_pct, format!(
                        "{{\"route\":[{}],\"profit_pct\":{},\"length\":{}}}",
                        route_json.join(","), pct_str, route.len()
                    )));
                    if cycles.len() >= max_cycles { break; }
                }
            }
        }
    }

    cycles.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap_or(std::cmp::Ordering::Equal));
    let jsons: Vec<String> = cycles.into_iter().map(|c| c.1).collect();
    format!("[{}]", jsons.join(","))
}
