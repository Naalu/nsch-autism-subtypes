/* Expectation-maximization for a latent class model on distinct answer patterns.
 *
 * The same arithmetic as fit_lca in lca.py for one random start, on rows that each
 * stand for `w` children. Compiled on first use by lca_fast.py.
 */
#include <math.h>
#include <stdlib.h>

/* One start. `pi` (K) and `th` (K x J) hold the start values and return the fit.
 * `r` (P x K) returns the class probabilities. Returns the log-likelihood. */
static double e_step(int P, int J, int K, const int *on, const int *len, const double *w, const double *pi, const double *th, double *lo, double *base, double *r) {
    double ll = 0.0;
    for (int k = 0; k < K; k++) {
        double s = log(pi[k] > 2.2250738585072014e-308 ? pi[k] : 2.2250738585072014e-308);
        for (int j = 0; j < J; j++) {
            double q = log1p(-th[k * J + j]);
            s += q;
            lo[j * K + k] = log(th[k * J + j]) - q;
        }
        base[k] = s;
    }
    for (int p = 0; p < P; p++) {
        double *row = r + (size_t)p * K, m = -1e300, t = 0.0;
        for (int k = 0; k < K; k++) row[k] = base[k];
        for (int a = 0; a < len[p]; a++) {
            const double *l = lo + (size_t)on[p * J + a] * K;
            for (int k = 0; k < K; k++) row[k] += l[k];
        }
        for (int k = 0; k < K; k++) if (row[k] > m) m = row[k];
        for (int k = 0; k < K; k++) { row[k] = exp(row[k] - m); t += row[k]; }
        for (int k = 0; k < K; k++) row[k] /= t;
        ll += w[p] * (m + log(t));
    }
    return ll;
}

double lca_em(int P, int J, int K, const int *on, const int *len, const double *w, double *pi, double *th, double *r, double tol, int max_iter, int *n_iter, int *converged) {
    double *lo = malloc(sizeof(double) * K * J), *base = malloc(sizeof(double) * K);
    double *tot = malloc(sizeof(double) * K), *yes = malloc(sizeof(double) * K * J), n = 0.0;
    for (int p = 0; p < P; p++) n += w[p];
    double ll = e_step(P, J, K, on, len, w, pi, th, lo, base, r);
    *converged = 0;
    int it = 0;
    for (it = 1; it <= max_iter; it++) {
        for (int k = 0; k < K; k++) tot[k] = 0.0;
        for (int i = 0; i < K * J; i++) yes[i] = 0.0;
        for (int p = 0; p < P; p++) {
            const double *row = r + (size_t)p * K;
            double c[64];
            for (int k = 0; k < K; k++) { c[k] = row[k] * w[p]; tot[k] += c[k]; }
            for (int a = 0; a < len[p]; a++) {
                double *y = yes + (size_t)on[p * J + a] * K;
                for (int k = 0; k < K; k++) y[k] += c[k];
            }
        }
        for (int k = 0; k < K; k++) {
            pi[k] = tot[k] / n;
            for (int j = 0; j < J; j++) {
                double v = tot[k] > 0 ? yes[j * K + k] / tot[k] : th[k * J + j];
                th[k * J + j] = v < 1e-6 ? 1e-6 : (v > 1 - 1e-6 ? 1 - 1e-6 : v);
            }
        }
        double next = e_step(P, J, K, on, len, w, pi, th, lo, base, r), gain = next - ll;
        ll = next;
        if (gain >= 0 && gain < tol) { *converged = 1; break; }
    }
    *n_iter = it > max_iter ? max_iter : it;
    free(lo); free(base); free(tot); free(yes);
    return ll;
}
