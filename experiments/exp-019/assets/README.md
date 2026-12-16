# assets/ — inputs that are not software

`zone-fl.dbc`: the front-left CAN FD bus. `WindowCommand` (0x100) and `WindowStatus` (0x101) are
64-byte CAN FD frames. The gateway routes the first onto the bus and the second off it, and the
probe sends and matches them by these names.
