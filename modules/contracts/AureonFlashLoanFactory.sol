// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title AureonFlashLoanFactory
 * @notice Production factory for deploying flash loan receivers per chain
 * @dev Deploys AureonFlashLoanReceiver with correct Aave pool + Uniswap router
 */

import {AureonFlashLoanReceiver} from "./AureonFlashLoanReceiver.sol";

contract AureonFlashLoanFactory {
    // Factory owner (admin for chain configuration)
    address public owner;

    // Deployed receiver tracking
    mapping(address => bool) public isDeployed;
    address[] public allReceivers;

    // Chain-specific configuration
    struct ChainConfig {
        address pool;
        address swapRouter;
    }

    mapping(uint256 => ChainConfig) public chainConfigs;

    event ReceiverDeployed(address receiver, address pool, address router, address owner);
    event ChainConfigSet(uint256 chainId, address pool, address router);
    event OwnershipTransferred(address previousOwner, address newOwner);

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    constructor() {
        owner = msg.sender;

        // Ethereum mainnet defaults
        chainConfigs[1] = ChainConfig({
            pool: 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2,
            swapRouter: 0xE592427A0AEce92De3Edee1F18E0157C05861564
        });
        // Arbitrum
        chainConfigs[42161] = ChainConfig({
            pool: 0x794a61358D6845594F94dc1DB02A252b5b4814aD,
            swapRouter: 0xE592427A0AEce92De3Edee1F18E0157C05861564
        });
        // Optimism
        chainConfigs[10] = ChainConfig({
            pool: 0x794a61358D6845594F94dc1DB02A252b5b4814aD,
            swapRouter: 0xE592427A0AEce92De3Edee1F18E0157C05861564
        });
        // Base
        chainConfigs[8453] = ChainConfig({
            pool: 0xA238Dd80C259a72e81d7e4664a9801593F98d1c5,
            swapRouter: 0x2626664c2603336E57B271c5C0b26F421741e481
        });
        // Polygon
        chainConfigs[137] = ChainConfig({
            pool: 0x794a61358D6845594F94dc1DB02A252b5b4814aD,
            swapRouter: 0xE592427A0AEce92De3Edee1F18E0157C05861564
        });
    }

    /**
     * @notice Deploy a new flash loan receiver for msg.sender
     */
    function deployReceiver() external returns (address) {
        uint256 chainId = block.chainid;
        ChainConfig memory config = chainConfigs[chainId];
        require(config.pool != address(0), "Chain not configured");

        AureonFlashLoanReceiver receiver = new AureonFlashLoanReceiver(
            config.pool,
            config.swapRouter,
            msg.sender
        );

        address addr = address(receiver);
        isDeployed[addr] = true;
        allReceivers.push(addr);

        emit ReceiverDeployed(addr, config.pool, config.swapRouter, msg.sender);
        return addr;
    }

    /**
     * @notice Deploy with custom pool/router
     */
    function deployReceiverCustom(address pool, address router) external returns (address) {
        require(pool != address(0), "Invalid pool");
        require(router != address(0), "Invalid router");

        AureonFlashLoanReceiver receiver = new AureonFlashLoanReceiver(pool, router, msg.sender);

        address addr = address(receiver);
        isDeployed[addr] = true;
        allReceivers.push(addr);

        emit ReceiverDeployed(addr, pool, router, msg.sender);
        return addr;
    }

    /**
     * @notice Set chain configuration (owner only)
     */
    function setChainConfig(uint256 chainId, address pool, address router) external onlyOwner {
        chainConfigs[chainId] = ChainConfig(pool, router);
        emit ChainConfigSet(chainId, pool, router);
    }

    /**
     * @notice Transfer factory ownership (owner only)
     */
    function transferOwnership(address newOwner) external onlyOwner {
        require(newOwner != address(0), "Invalid owner");
        emit OwnershipTransferred(owner, newOwner);
        owner = newOwner;
    }

    /**
     * @notice Get all deployed receivers
     */
    function getAllReceivers() external view returns (address[] memory) {
        return allReceivers;
    }

    /**
     * @notice Get receiver count
     */
    function getReceiverCount() external view returns (uint256) {
        return allReceivers.length;
    }
}
