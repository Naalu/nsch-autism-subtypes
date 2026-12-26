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
rows <- list()
for (path in sort(list.files(folder, "csv$", full.names = TRUE))) {
  name <- strsplit(sub(".csv", "", basename(path)), "_")[[1]]; G <- if (name[1] == "children") 3 else 2
  d <- read.csv(path); set.seed(as.integer(name[3]) + 1); all <- fit(d, G)
  theirs <- mean(replicate(10, { o <- sample(nrow(d)); a <- o[1:(nrow(d) %/% 2)]; b <- setdiff(o, a); adjustedRandIndex(sort_by(d[a, ], all[a], d[b, ], G), all[b]) }))
  o <- sample(nrow(d)); a <- o[1:(nrow(d) %/% 2)]; b <- setdiff(o, a)
  halves <- adjustedRandIndex(sort_by(d[a, ], fit(d[a, ], G), d[b, ], G), fit(d[b, ], G))
  rows[[path]] <- data.frame(age = name[1], model = gsub("-", " ", name[2]), sample = as.integer(name[3]), their_check = theirs, separate_halves = halves, smallest = min(table(all)) / nrow(d))
  cat(name, round(theirs, 2), round(halves, 2), "\n")
  write.csv(do.call(rbind, rows), file.path(folder, "clustmd_out.txt"), row.names = FALSE)
}
