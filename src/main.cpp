#include <std_include.hpp>

#include "console.hpp"
#include "server.hpp"
#include "crypto_key.hpp"

namespace
{
	constexpr uint16_t DEFAULT_PORT = 20810;

	bool parse_port(const char* text, uint16_t& port)
	{
		if (!text || !*text)
		{
			return false;
		}

		errno = 0;
		char* end = nullptr;
		const auto value = std::strtol(text, &end, 10);
		if (errno != 0 || end == text || *end != '\0' || value < 1 || value > 0xFFFF)
		{
			return false;
		}

		port = static_cast<uint16_t>(value);
		return true;
	}

	void unsafe_main(const uint16_t port)
	{
		crypto_key::get();

		console::log("Creating socket on port %hu", port);

		network::address a{"0.0.0.0"};
		a.set_port(port);
		server s{a};

		console::signal_handler handler([&s]()
		{
			s.stop();
		});

		s.run();

		console::log("Terminating server...");
	}
}


int main(const int argc, const char** argv)
{
	console::set_title("AlterWare Master");
	console::log("AlterWare Master");

	uint16_t port = DEFAULT_PORT;
	if (argc > 1 && !parse_port(argv[1], port))
	{
		console::error("Invalid port '%s' (expected 1-65535)", argv[1]);
		return 1;
	}

	try
	{
		unsafe_main(port);
	}
	catch (std::exception& e)
	{
		console::error("Fatal error: %s", e.what());
		return -1;
	}

	return 0;
}
