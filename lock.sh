# shellcheck shell=bash
# Sourced from the project root. setup passes this same locked descriptor to children.
if ! [[ /proc/self/fd/9 -ef . ]]; then
    exec 9< .
fi
flock -n 9 || { echo 'Another Nitro-Gruvbox operation is running in this checkout.' >&2; exit 1; }
# Coordinate different checkouts and accounts on Kali's sticky /run/lock.
# Only flock a directory, never open a shared pathname for writing.
lock_dir=/run/lock/nitro-gruvbox
if ! [[ -d $lock_dir ]]; then
    (umask 022; mkdir -m 755 "$lock_dir") || [[ -d $lock_dir ]]
fi
[[ -d $lock_dir && ! -L $lock_dir ]] || { echo 'Unsafe setup lock directory.' >&2; exit 1; }
if ! [[ /proc/self/fd/8 -ef $lock_dir ]]; then
    exec 8< "$lock_dir"
fi
flock -n 8 || { echo 'Another Nitro-Gruvbox operation is running on this machine.' >&2; exit 1; }
