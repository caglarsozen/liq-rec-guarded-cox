# Run from the repository root.
source("00_START.R")
source("R/install_snapshot.R")
liq_verify_public_snapshot()
liq_with_environment(liq_public_environment("market",getwd()),{
  cfg <- liq$liq_config()
  cfg$mode <- "full"
  cfg$data_mode <- "csv"
  cfg$frozen_file <- ""
  cfg$out_dir <- file.path(getwd(),"results","revised_design")
  cfg$run_simulation <- FALSE
  cfg$shock_q <- .85
  cfg$recovery_q <- .50
  cfg$k <- 5L
  liq$liq_packages(cfg)
  liq$liq_validate_config(cfg)
  liq$liq_dir(cfg$out_dir)
  dat <- liq$liq_get_data(cfg)
  cc <- dat$cfg
  stopifnot(cc$shock_q==.85,cc$recovery_q==.50,cc$k==5L)
  features <- liq$liq_raw_features(dat$panel,cc)
  liq$liq_v480_numerical_reset()
  fit <- liq$liq_outer(features,dat$calendar,cc,fold=cc$fold,out=cc$out_dir,inference=FALSE)
  write.csv(fit$point,file.path(cc$out_dir,"scores.csv"),row.names=FALSE)
  write.csv(fit$heads$gate,file.path(cc$out_dir,"gate.csv"),row.names=FALSE)
  write.csv(fit$blocks$TEST,file.path(cc$out_dir,"events.csv"),row.names=FALSE)
})
