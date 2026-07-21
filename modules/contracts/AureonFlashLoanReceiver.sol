// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title AureonFlashLoanReceiver
 * @notice Production Aave V3 Flash Loan Receiver for JDL.X Mainnet
 * @dev Executes triangular arbitrage via Aave V3 flash loans + Uniswap V3 swaps
 * All parameters enforced on-chain: min profit, max slippage, authorized caller
 */

import {IFlashLoanSimpleReceiver} from "https://github.com/aave/aave-v3-core/blob/master/contracts/interfaces/IFlashLoanSimpleReceiver.sol";
import {IPoolAddressesProvider} from "https://github.com/aave/aave-v3-core/blob/master/contracts/interfaces/IPoolAddressesProvider.sol";
import {IERC20} from "https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/token/ERC20/utils/SafeERC20.sol";
import {ISwapRouter} from "@uniswap/v3-periphery/contracts/interfaces/ISwapRouter.sol";

contract AureonFlashLoanReceiver is IFlashLoanSimpleReceiver {
    using SafeERC20 for IERC20;

    // Aave V3 Pool addresses per chain
    address public immutable POOL;
    IPoolAddressesProvider public immutable ADDRESSES_PROVIDER;

    // Uniswap V3 Router
    ISwapRouter public immutable SWAP_ROUTER;

    // Owner authorization
    address public owner;

    // Min profit threshold (in USD 18-decimal scale)
    uint256 public minProfitUSD;

    // Emergency pause
    bool public paused;

    // Accumulated profit tracking
    mapping(address => uint256) public totalProfitByToken;

    // Events
    event FlashLoanExecuted(
        address asset,
        uint256 amount,
        uint256 premium,
        uint256 grossProfit,
        uint256 netProfit,
        address initiator
    );

    event ProfitWithdrawn(address token, uint256 amount, address to);
    event OwnershipTransferred(address previousOwner, address newOwner);
    event Paused(bool paused);
    event MinProfitUpdated(uint256 newMinProfit);

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    modifier notPaused() {
        require(!paused, "Paused");
        _;
    }

    constructor(address _pool, address _swapRouter, address _owner) {
        require(_pool != address(0), "Invalid pool");
        require(_swapRouter != address(0), "Invalid router");
        require(_owner != address(0), "Invalid owner");

        POOL = _pool;
        ADDRESSES_PROVIDER = IPoolAddressesProvider(
            0x2f39d218133AFaB8F2B819B1066c7E434Ad94E9e // Ethereum mainnet default, override per deployment
        );
        SWAP_ROUTER = ISwapRouter(_swapRouter);
        owner = _owner;
        minProfitUSD = 2 ether; // $2 minimum
    }

    /**
     * @notice Execute flash loan arbitrage: borrow -> buy -> sell -> repay
     * @param asset Token to borrow (address)
     * @param amount Amount to borrow
     * @param tokenInter Intermediate token for triangular arb
     * @param buyFee Uniswap V3 fee tier for buy leg (100, 500, 3000, 10000)
     * @param sellFee Uniswap V3 fee tier for sell leg
     * @param minProfit Minimum profit required (in asset token units)
     * @param minOut0 Minimum output for the buy leg (in tokenInter units)
     * @param minOut1 Minimum output for the sell leg (in asset token units)
     */
    function executeFlashArbitrage(
        address asset,
        uint256 amount,
        address tokenInter,
        uint24 buyFee,
        uint24 sellFee,
        uint256 minProfit,
        uint256 minOut0,
        uint256 minOut1
    ) external onlyOwner notPaused {
        require(asset != address(0), "Invalid asset");
        require(tokenInter != address(0), "Invalid intermediate");
        require(amount > 0, "Amount must be > 0");
        require(buyFee == 100 || buyFee == 500 || buyFee == 3000 || buyFee == 10000, "Invalid buy fee");
        require(sellFee == 100 || sellFee == 500 || sellFee == 3000 || sellFee == 10000, "Invalid sell fee");

        // Encode params for callback
        bytes memory params = abi.encode(tokenInter, buyFee, sellFee, minProfit, minOut0, minOut1);

        // Initiate Aave V3 simple flash loan
        IFlashLoanSimpleReceiver(POOL).flashLoanSimple(
            address(this),
            asset,
            amount,
            params,
            0
        );
    }

    /**
     * @notice Aave V3 flash loan callback
     * @dev This is called by Aave Pool after sending us the borrowed funds
     * We execute the arbitrage trades here, then repay
     */
    function executeOperation(
        address asset,
        uint256 amount,
        uint256 premium,
        address initiator,
        bytes calldata params
    ) external override returns (bool) {
        require(msg.sender == POOL, "Invalid caller");
        require(initiator == owner, "Unauthorized initiator");

        (address tokenInter, uint24 buyFee, uint24 sellFee, uint256 minProfit, uint256 minOut0, uint256 minOut1) =
            abi.decode(params, (address, uint24, uint24, uint256, uint256, uint256));

        uint256 balanceBefore = IERC20(asset).balanceOf(address(this));

        // Step 1: Approve router to spend borrowed tokens for buy leg
        IERC20(asset).approve(address(SWAP_ROUTER), amount);

        // Step 2: Buy intermediate token via Uniswap V3
        uint256 interAmount = SWAP_ROUTER.exactInputSingle(
            ISwapRouter.ExactInputSingleParams({
                tokenIn: asset,
                tokenOut: tokenInter,
                fee: buyFee,
                recipient: address(this),
                deadline: block.timestamp + 60,
                amountIn: amount,
                amountOutMinimum: minOut0, // Per-hop slippage floor (final profit check remains the backstop)
                sqrtPriceLimitX96: 0
            })
        );

        // Step 3: Approve router to spend intermediate tokens for sell leg
        IERC20(tokenInter).approve(address(SWAP_ROUTER), interAmount);

        // Step 4: Sell back to borrowed asset via Uniswap V3
        uint256 returnedAmount = SWAP_ROUTER.exactInputSingle(
            ISwapRouter.ExactInputSingleParams({
                tokenIn: tokenInter,
                tokenOut: asset,
                fee: sellFee,
                recipient: address(this),
                deadline: block.timestamp + 60,
                amountIn: interAmount,
                amountOutMinimum: minOut1,
                sqrtPriceLimitX96: 0
            })
        );

        uint256 balanceAfter = IERC20(asset).balanceOf(address(this));
        uint256 grossProfit = balanceAfter - balanceBefore;
        uint256 netProfit = grossProfit - premium;

        // Enforce minimum profit
        require(netProfit >= minProfit, "Profit below minimum");
        require(netProfit > 0, "No profit");

        // Approve Aave pool to pull repayment
        IERC20(asset).approve(POOL, amount + premium);

        // Track profit
        totalProfitByToken[asset] += netProfit;

        emit FlashLoanExecuted(asset, amount, premium, grossProfit, netProfit, initiator);

        return true;
    }

    /**
     * @notice Withdraw accumulated profits
     */
    function withdrawToken(address token, uint256 amount) external onlyOwner {
        require(amount > 0, "Amount must be > 0");
        IERC20(token).safeTransfer(owner, amount);
        emit ProfitWithdrawn(token, amount, owner);
    }

    /**
     * @notice Withdraw entire token balance
     */
    function withdrawAll(address token) external onlyOwner {
        uint256 balance = IERC20(token).balanceOf(address(this));
        require(balance > 0, "No balance");
        IERC20(token).safeTransfer(owner, balance);
        emit ProfitWithdrawn(token, balance, owner);
    }

    /**
     * @notice Check token balance
     */
    function tokenBalance(address token) external view returns (uint256) {
        return IERC20(token).balanceOf(address(this));
    }

    /**
     * @notice Update minimum profit threshold
     */
    function setMinProfit(uint256 _minProfit) external onlyOwner {
        minProfitUSD = _minProfit;
        emit MinProfitUpdated(_minProfit);
    }

    /**
     * @notice Emergency pause/unpause
     */
    function setPaused(bool _paused) external onlyOwner {
        paused = _paused;
        emit Paused(_paused);
    }

    /**
     * @notice Transfer ownership
     */
    function transferOwnership(address newOwner) external onlyOwner {
        require(newOwner != address(0), "Invalid owner");
        emit OwnershipTransferred(owner, newOwner);
        owner = newOwner;
    }

    /**
     * @notice Receive ETH
     */
    receive() external payable {}
}
