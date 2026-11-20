# PQ DC networking plan

Aim: list the steps to a post-quantum (PQ) decoupled consensus (DC) spec.

*Provisional. This list will change.*

1. **Move eth-slot-sim to work with PQ sized messages.**
   [eth-slot-sim](https://github.com/sukunrt/eth-slot-sim),
   [setup](../../benchmarking/eth-slot-sim.md). PQ sizes: 2,404 B XMSS
   signatures, ~303 KB aggregates ([PQ DC Simple](pq-dc-simple.md)).
2. **Integrate Waggle into the simulator.** Waggle is the libp2p protocol
   `/waggle/1.0`, used by
   [EIP-8411 #12671](https://github.com/ethereum/EIPs/pull/12671).
3. **Integrate EIP-8334 and EIP-8411 for attestation and block broadcast.**
   [EIP-8334](https://github.com/ethereum/EIPs/pull/11905) (bundled attestation
   propagation, [slides](eip-8334.html)).
   [EIP-8411](https://eips.ethereum.org/EIPS/eip-8411) (fast execution payload
   broadcast).
4. **PQ DC Simple simulations with round length = 32.** See
   [PQ DC Simple](pq-dc-simple.md) ([page](pq-dc-simple.html)).
5. **Cut the one slot inclusion delay to 0 slots.** Context: problem 5 in
   [PQ DC Simple](pq-dc-simple.md#problems).
6. **Reduce time to finality to 8 slots.** See
   [requirements](../../design/requirements.md) (round and timing).
7. **PQ DC networking specs.** Starting point: the `pq-dc` branch of
   [consensus-specs](https://github.com/ethereum/consensus-specs/tree/pq-dc).
