# `std.collections`

std.collections — hash maps and sets.

`HashMap[K, V]` and `HashSet[K]` are generic and own their entries; keys
implement `Hash + Eq`. Growth is fallible: insertion returns an error
instead of aborting, and `HashMap.find` gives an index for borrowed access
to a key and its value.

`Map` (`usize -> usize`) and `Set` (`usize`) are compact non-generic
variants. Their constructors and insertion are fallible and lookup returns
`Option`:

```quazi
import std.collections.Map;
import std.collections.MapError;

fn example() Result[usize, MapError] {
    var map: Map = Map.new()?;
    map.insert(7, 42)?;
    ret Ok(map.get(7).unwrap());
}
```

This module has no public declarations.
