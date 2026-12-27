# make -C research/paper  -> regenerates numbers from research/results and builds the PDF
all: numbers figs tooldemo workshop bench
numbers:
	python3 scripts/make_numbers.py
figs:
	python3 scripts/make_figs.py
workshop:
	cd $@ && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
bench:
	python3 negative/make_numbers.py
	python3 bench/make_bench_numbers.py
	cd $@ && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
tooldemo:
	cd $@ && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
clean:
	cd bench && latexmk -C
	cd tooldemo && latexmk -C
	cd workshop && latexmk -C
.PHONY: all numbers figs tooldemo workshop bench clean
