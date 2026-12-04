#pragma once

#include <cstddef>

// Runtime limits for registered game servers.
//
// Both values come from the environment and are read once per process:
//   AW_MAX_SERVERS_PER_IP    maximum entries per source IP (0 = unlimited, default 25)
//   AW_MAX_SERVERS_PER_GAME  maximum entries per (game, source IP) (0 = unlimited, default 10)
namespace limits
{
	std::size_t max_servers_per_ip();
	std::size_t max_servers_per_game();
}
