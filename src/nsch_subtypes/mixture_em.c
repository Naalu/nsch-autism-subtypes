/* EM for a mixture whose measures are unrelated within a group: normal scores and ordered or unordered levels.
 * x: n rows of p normal scores. z: n rows of q level numbers; levels of measure j start at offset[j], n_levels in all.
 * share[k], mean[k*p+j], var[k*p+j], prob[k*n_levels+offset[j]+level] hold the start and receive the result.
 * equal_var: one variance per score for all groups. post: n rows of K. Returns the log-likelihood. */
#include <math.h>
#include <stdlib.h>
#include <string.h>

double mixture_em(const double *x, const int *z, int n, int p, int q, const int *offset, int n_levels, int K, int equal_var,
                  double min_var, double tol, int max_iter, double *share, double *mean, double *var, double *prob, double *post)
{
    double *lp = malloc(sizeof(double) * K * (n_levels + 1)), *cons = malloc(sizeof(double) * K), old = -INFINITY, ll = 0;
    double *nk = malloc(sizeof(double) * K);
    for (int it = 0; it <= max_iter; it++) {
        for (int k = 0; k < K; k++) {
            cons[k] = log(share[k] > 1e-300 ? share[k] : 1e-300);
            for (int j = 0; j < p; j++) cons[k] -= 0.5 * log(6.283185307179586 * var[k * p + j]);
            for (int l = 0; l < n_levels; l++) lp[k * n_levels + l] = log(prob[k * n_levels + l] > 1e-12 ? prob[k * n_levels + l] : 1e-12);
        }
        ll = 0;
        for (int i = 0; i < n; i++) {
            double top = -INFINITY, sum = 0, *r = post + (long)i * K;
            for (int k = 0; k < K; k++) {
                double v = cons[k];
                for (int j = 0; j < p; j++) { double d = x[i * p + j] - mean[k * p + j]; v -= 0.5 * d * d / var[k * p + j]; }
                for (int j = 0; j < q; j++) v += lp[k * n_levels + offset[j] + z[i * q + j]];
                r[k] = v; if (v > top) top = v;
            }
            for (int k = 0; k < K; k++) { r[k] = exp(r[k] - top); sum += r[k]; }
            for (int k = 0; k < K; k++) r[k] /= sum;
            ll += top + log(sum);
        }
        if (it == max_iter || fabs(ll - old) < tol) break;
        old = ll;
        memset(nk, 0, sizeof(double) * K); memset(mean, 0, sizeof(double) * K * p); memset(prob, 0, sizeof(double) * K * n_levels);
        for (int i = 0; i < n; i++) for (int k = 0; k < K; k++) {
            double r = post[(long)i * K + k]; nk[k] += r;
            for (int j = 0; j < p; j++) mean[k * p + j] += r * x[i * p + j];
            for (int j = 0; j < q; j++) prob[k * n_levels + offset[j] + z[i * q + j]] += r;
        }
        for (int k = 0; k < K; k++) {
            double m = nk[k] > 1e-9 ? nk[k] : 1e-9; share[k] = nk[k] / n;
            for (int j = 0; j < p; j++) mean[k * p + j] /= m;
            for (int l = 0; l < n_levels; l++) prob[k * n_levels + l] /= m;
        }
        memset(var, 0, sizeof(double) * K * p);
        for (int i = 0; i < n; i++) for (int k = 0; k < K; k++) {
            double r = post[(long)i * K + k];
            for (int j = 0; j < p; j++) { double d = x[i * p + j] - mean[k * p + j]; var[k * p + j] += r * d * d; }
        }
        for (int j = 0; j < p; j++) {
            double all = 0; for (int k = 0; k < K; k++) all += var[k * p + j];
            for (int k = 0; k < K; k++) {
                double v = equal_var ? all / n : var[k * p + j] / (nk[k] > 1e-9 ? nk[k] : 1e-9);
                var[k * p + j] = v > min_var ? v : min_var;
            }
        }
    }
    free(lp); free(cons); free(nk);
    return ll;
}
