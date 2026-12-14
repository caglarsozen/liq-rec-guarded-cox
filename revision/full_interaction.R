# Run from the repository root.
source("00_START.R")
liq_with_environment(liq_public_environment("full",getwd()), {
  cc <- liq$liq_v480_config("full")
  liq$liq_packages(cc)
  folder <- file.path(getwd(),"results","interaction_check")
  dir.create(folder,recursive=TRUE,showWarnings=FALSE)
  liq$original_design <- liq$liq_hazard_design
  extended <- eval(quote(function(e,prep,H,training=TRUE) {
    z <- original_design(e,prep,H,training)
    late <- as.numeric(z$day>10L)
    z$x <- cbind(z$x,late=late,momentum_late=late*e$lsi_mom5[z$event_row])
    z
  }),envir=liq)
  replications <- commandArgs(trailingOnly=TRUE)
  if (!length(replications)) replications <- seq_len(100L)
  for (j in as.integer(replications)) {
    liq$liq_v480_numerical_reset()
    cat("Replication", j, "\n")
    d <- liq$liq_simulated_events(cc,"non_PH",j)
    b <- liq$liq_v470_blocks(d)
    liq$liq_require_simulation_support(d$events,b,cc)
    cand <- liq$liq_candidates(b$TRAIN,b$CAL_FIT,b$GUARD,b$TEST,cc)
    hd <- liq$liq_heads(cand,b$GUARD,cc)
    liq$liq_hazard_design <- extended
    hz <- tryCatch(liq$liq_fit_hazard(b$TRAIN,cc),finally={liq$liq_hazard_design <- liq$original_design})
    liq$liq_hazard_design <- extended
    hp <- tryCatch(liq$liq_predict_hazard(hz,b$TEST,cc$horizons),finally={liq$liq_hazard_design <- liq$original_design})
    preds <- hd$test[c("LIQ_Brier","Logit_raw","Cox_raw","Hazard_raw","Historical_cal","Regime_cal")]
    preds$Interaction <- hp
    score <- liq$liq_evaluate(b$TEST,preds,cc,character())
    stopifnot(all(is.finite(hp)), all(hp>=0), all(hp<=1),
              all(hp[,-1L] >= hp[,-ncol(hp)]))
    score$replication <- j
    write.csv(score,file.path(folder,sprintf("rep_%03d.csv",j)),row.names=FALSE)
  }
})
