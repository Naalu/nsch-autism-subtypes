# Step 47, second half: ten samples per model and age group sorted with the package the preprint used (clustMD, model EVI).
# Usage: Rscript scripts/47_clustmd_check.R FOLDER   (FOLDER from 47_minimally_speaking_groups.py --part export)
suppressMessages(library(clustMD)); suppressMessages(library(mclust))
folder <- commandArgs(TRUE)[1]
if (is.na(folder)) folder <- get("folder_in")
levels_of <- c(language = 3, cognition = 3, motor = 5)
fit <- function(d, G) {
  X <- cbind(social = as.numeric(scale(d$social)), language = d$language + 1, cognition = d$cognition + 1, motor = d$motor + 1)
  invisible(capture.output(m <- clustMD(X = X, G = G, CnsIndx = 1, OrdIndx = 4, Nnorms = 20000, MaxIter = 500, model = "EVI", autoStop = TRUE, stop.tol = 1e-4)))
  m$cl
}
sort_by <- function(train, cl, test, G) {  # classifier with unrelated measures within a group
  score <- sapply(1:G, function(g) {
    a <- train[cl == g, ]; if (nrow(a) < 2) return(rep(-Inf, nrow(test)))
    s <- log(nrow(a)) + dnorm(test$social, mean(a$social), max(sd(a$social), 1e-3), log = TRUE)
    for (v in names(levels_of)) { p <- (tabulate(a[[v]] + 1, levels_of[v]) + .5) / (nrow(a) + .5 * levels_of[v]); s <- s + log(p)[test[[v]] + 1] }
    s })
  max.col(score)
}
one_sample <- function(d, G) {
  all <- fit(d, G)
  theirs <- mean(replicate(10, { o <- sample(nrow(d)); a <- o[1:(nrow(d) %/% 2)]; b <- setdiff(o, a); adjustedRandIndex(sort_by(d[a, ], all[a], d[b, ], G), all[b]) }))
  o <- sample(nrow(d)); a <- o[1:(nrow(d) %/% 2)]; b <- setdiff(o, a)
  halves <- adjustedRandIndex(sort_by(d[a, ], fit(d[a, ], G), d[b, ], G), fit(d[b, ], G))
  c(theirs, halves, min(table(all)) / nrow(d))
}
out <- file.path(folder, "clustmd_out.txt")
rows <- if (file.exists(out)) { old <- read.csv(out); if (!"failed" %in% names(old)) old$failed <- 0; list(old) } else list()
done <- if (length(rows)) paste(rows[[1]]$age, gsub(" ", "-", rows[[1]]$model), rows[[1]]$sample, sep = "_") else character()
for (path in sort(list.files(folder, "csv$", full.names = TRUE))) {
  id <- sub(".csv", "", basename(path)); if (id %in% done) next
  name <- strsplit(id, "_")[[1]]; G <- if (name[1] == "children") 3 else 2
  d <- read.csv(path); seed <- as.integer(name[3]) + 1; failed <- 0
  repeat {  # clustMD sometimes stops with an error on a half; then other halves are drawn, and the failures are counted
    set.seed(seed + 100 * failed); r <- tryCatch(one_sample(d, G), error = function(e) NULL)
    if (!is.null(r) || failed == 5) break
    failed <- failed + 1
  }
  if (is.null(r)) r <- rep(NA, 3)
  rows[[path]] <- data.frame(age = name[1], model = gsub("-", " ", name[2]), sample = as.integer(name[3]), their_check = r[1], separate_halves = r[2], smallest = r[3], failed = failed)
  cat(name, round(r, 2), failed, "\n")
  write.csv(do.call(rbind, rows), out, row.names = FALSE)
}
