#!/bin/sh
set -eu
case "${1:-}" in
    compute) shift; exec python -m practice24.compute "$@" ;;
    serve) shift; exec python -m practice24.web "$@" ;;
    *) echo "Usage: ./run.sh {compute INPUT|serve [--config FILE]}" >&2
       exit 2 ;;
esac
