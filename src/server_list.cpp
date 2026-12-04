#include "std_include.hpp"
#include "server_list.hpp"

#include <console.hpp>

namespace
{
	std::size_t count_servers_for_ip(server_list& list, const network::address& address)
	{
		const auto target = address.get_in_addr().sin_addr.s_addr;
		auto count = std::size_t{0};

		list.iterate([&count, target](server_list::iteration_context& context)
		{
			if (context.get_address().get_in_addr().sin_addr.s_addr == target)
			{
				++count;
			}
		});

		return count;
	}
}

void server_list::find_registered_servers(const game_type game, const int protocol, const access_func& accessor)
{
	this->iterate([&](iteration_context& context)
	{
		auto& server = context.get();
		if (server.registered && server.game == game && server.protocol == protocol)
		{
			accessor(server, context.get_address());
		}
	});
}

void server_list::find_registered_servers(const game_type game, const int protocol,
                                          const const_access_func& accessor) const
{
	this->iterate([&](const iteration_context& context)
	{
		const auto& server = context.get();
		if (server.registered && server.game == game && server.protocol == protocol)
		{
			accessor(server, context.get_address());
		}
	});
}

void server_list::heartbeat(const network::address& address)
{
	const auto limit = limits::max_servers_per_ip();
	if (limit > 0 && count_servers_for_ip(*this, address) >= limit)
	{
		console::log("Rejecting heartbeat from %s: AW_MAX_SERVERS_PER_IP (%zu) reached",
		             address.to_string().c_str(), limit);
		return;
	}

	this->insert(address, [](game_server& server)
	{
		if (server.state == game_server::state::can_ping)
		{
			server.heartbeat = std::chrono::high_resolution_clock::now();
			server.state = game_server::state::needs_ping;
		}
	});
}
