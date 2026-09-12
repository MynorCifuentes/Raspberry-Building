set pagination off
file arm64_stats
break calc_avg
run
printf "MAX w12=%d MIN w13=%d SUM w14=%d COUNT w15=%d\n", $w12, $w13, $w14, $w15
break prepare_output
continue
printf "AVG w18=%d\n", $w18
continue
quit
